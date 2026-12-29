#!/usr/bin/env python3
"""Load a Dutchman build onto a board and show its console, or debug it.

Normally called through "make hw-test INTERACTIVE=1", with DEBUG=1 to debug.
"""

import argparse
import json
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import tomllib
import zipfile
from pathlib import Path
from typing import NamedTuple

ROOT = Path(__file__).resolve().parent.parent


class BoardError(Exception):
    """A problem to report to the user without a traceback."""


class Build(NamedTuple):
    project: str
    app: str
    elf: str
    bitstream: str
    ps7_init: str


def _choose(kind, option, wanted, available):
    if wanted:
        if wanted not in available:
            raise BoardError(f"unknown {kind} '{wanted}', choose from: {', '.join(available) or 'none'}")
        return wanted
    if len(available) != 1:
        raise BoardError(f"choose the {kind} with {option}=<name>: {', '.join(available) or 'none found'}")
    return available[0]


def find_build(out_dir, project=None, app=None, build_dir=None, root=ROOT):
    """Find a finished Dutchman build and unpack its bitstream and ps7_init.tcl into out_dir.

    This is the only code that knows how Dutchman lays out its output.
    """
    manifests = {}
    for path in sorted(Path(root).glob("prj/*/dutchman.toml")):
        manifest = tomllib.loads(path.read_text())
        manifests[manifest["name"]] = manifest
    project = _choose("project", "PROJECT", project, list(manifests))
    app = _choose("application", "APP", app, list(manifests[project].get("apps", {})))

    build_root = Path(build_dir) if build_dir else Path(root) / "build"
    output = build_root.resolve() / project
    xsa = output / "bit" / f"{project}.xsa"
    elf = output / "vitis" / app / "build" / f"{app}.elf"

    def not_ready(reason, flow):
        command = f"make build PROJECT={project} FLOW={flow}"
        if flow == "sw":
            command += f" APP={app}"
        if build_dir:
            command += f" BUILD_DIR={build_dir}"
        return BoardError(f"{reason}\nBuild it first: {command}")

    try:
        record = json.loads((output / "build.json").read_text())
    except FileNotFoundError:
        raise not_ready(f"no build of {project} in {build_root}", "all") from None
    if record.get("schema") != 1:
        raise BoardError(f"{output / 'build.json'} has a format this script does not know")

    def check(stage, flow):
        state = record["stages"].get(stage, {}).get("state", "not built")
        if state != "success":
            raise not_ready(f"{project}: stage '{stage}' is not ready ({state})", flow)

    check("bitstream", "all")
    check("platform", "sw")
    check(f"app:{app}", "sw")
    for path, flow in ((xsa, "all"), (elf, "sw")):
        if not path.is_file():
            raise not_ready(f"{path} is missing", flow)

    # The XSA holds the bitstream and the matching processor setup.
    with zipfile.ZipFile(xsa) as archive:
        names = archive.namelist()
        bitstreams = [name for name in names if name.endswith(".bit")]
        if len(bitstreams) != 1 or "ps7_init.tcl" not in names:
            raise not_ready(f"{xsa} does not hold one bitstream and a ps7_init.tcl", "all")
        bitstream = archive.extract(bitstreams[0], out_dir)
        ps7_init = archive.extract("ps7_init.tcl", out_dir)

    return Build(project, app, str(elf), bitstream, ps7_init)


def get_strategy(board_file):
    from labgrid import Environment

    if not Path(board_file).is_file():
        raise BoardError(f"board file {board_file} not found")
    strategy = Environment(str(board_file)).get_target().get_strategy()
    if not shutil.which(strategy.xsdb.tool):
        raise BoardError("xsdb not found: run 'source ./setup.env' first")
    return strategy


def run(strategy, build):
    """Load the application, then show the console until Ctrl-C."""
    from pexpect import TIMEOUT

    strategy.set_files(build.elf, build.bitstream, build.ps7_init)
    strategy.transition("running")
    print(f"{build.app} is running. Ctrl-C closes the console and leaves it running.", file=sys.stderr)
    while True:
        try:
            data = strategy.console.read(timeout=0.5)
        except TIMEOUT:
            continue
        sys.stdout.buffer.write(data)
        sys.stdout.buffer.flush()


def _log_console(port, path, stop):
    with open(path, "wb", buffering=0) as log:
        while not stop.is_set():
            log.write(port.read(port.in_waiting or 1))


def debug(strategy, build, log_path):
    """Load the application, stop at main and hand the terminal to xsdb."""
    import serial

    target = strategy.target
    resource = strategy.console.port
    target.await_resources([resource])
    target.activate(strategy.xsdb)

    log_path.parent.mkdir(parents=True, exist_ok=True)
    stop = threading.Event()
    with serial.Serial(resource.port, resource.speed, timeout=0.2) as port:
        reader = threading.Thread(target=_log_console, args=(port, log_path, stop), daemon=True)
        reader.start()
        print(f"Console output goes to {log_path}\nType 'con' to continue and 'exit' to leave.", file=sys.stderr)
        # Ctrl-C belongs to xsdb. A handler, unlike SIG_IGN, is not inherited by it.
        previous = signal.signal(signal.SIGINT, lambda *_: None)
        try:
            strategy.xsdb.debug(build.elf, bitstream=build.bitstream, ps7_init=build.ps7_init)
        finally:
            signal.signal(signal.SIGINT, previous)
            stop.set()
            reader.join()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--debug", action="store_true", help="stop at main and open an xsdb prompt")
    parser.add_argument("--board", default=ROOT / "board" / "zybo.yaml", help="labgrid environment file")
    parser.add_argument("--project")
    parser.add_argument("--app")
    parser.add_argument("--build-dir")
    args = parser.parse_args(argv)

    with tempfile.TemporaryDirectory(prefix="aimbot-board-") as out_dir:
        try:
            build = find_build(out_dir, args.project, args.app, args.build_dir)
            strategy = get_strategy(args.board)
        except BoardError as e:
            sys.exit(f"error: {e}")

        from labgrid.exceptions import NoResourceFoundError
        from labgrid.strategy import StrategyError
        from serial import SerialException

        print(f"Loading {build.elf}", file=sys.stderr)
        try:
            if args.debug:
                log_dir = Path(args.build_dir or ROOT / "build").resolve() / "board"
                debug(strategy, build, log_dir / f"{build.project}-console.log")
            else:
                run(strategy, build)
        except KeyboardInterrupt:
            print(file=sys.stderr)
        except (StrategyError, NoResourceFoundError, SerialException, subprocess.CalledProcessError) as e:
            cause = e.__cause__ if isinstance(e, StrategyError) and e.__cause__ else e
            if isinstance(cause, NoResourceFoundError):
                sys.exit("error: board not found. Is it connected over USB and switched on?")
            if isinstance(cause, subprocess.CalledProcessError):
                output = cause.output or b""
                if isinstance(output, bytes):
                    output = output.decode(errors="replace")
                sys.exit(f"error: xsdb failed with exit code {cause.returncode}\n{output}".rstrip())
            sys.exit(f"error: {cause}")


if __name__ == "__main__":
    main()
