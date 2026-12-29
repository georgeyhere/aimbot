"""Tests for board/ that need no board."""

import json
import zipfile
from pathlib import Path
from unittest import mock

import pytest
from board import BoardError, find_build
from labgrid import Environment
from labgrid.pytestplugin.hooks import LABGRID_ENV_KEY
from labgrid.strategy import StrategyError

BOARD_FILE = Path(__file__).parent.parent / "board" / "zybo.yaml"


class Repo:
    """A repository with finished builds, laid out like Dutchman's."""

    def __init__(self, root):
        self.root = root
        self.build_dir = root / "build"
        self.out = root / "out"

    def add(self, project="demo", apps=("hello",)):
        source = self.root / "prj" / project
        source.mkdir(parents=True)
        tables = "".join(f"[apps.{app}]\nsources = []\n" for app in apps)
        (source / "dutchman.toml").write_text(f'name = "{project}"\n{tables}')

        output = self.build_dir / project
        (output / "bit").mkdir(parents=True)
        self.write_xsa(project, {f"{project}.bit": "bits", "ps7_init.tcl": "init"})
        for app in apps:
            elf = self.elf(project, app)
            elf.parent.mkdir(parents=True)
            elf.touch()
        stages = ["bitstream", "platform", *(f"app:{app}" for app in apps)]
        self.write_record(project, {stage: {"state": "success"} for stage in stages})

    def elf(self, project="demo", app="hello"):
        return self.build_dir / project / "vitis" / app / "build" / f"{app}.elf"

    def write_xsa(self, project, files):
        with zipfile.ZipFile(self.build_dir / project / "bit" / f"{project}.xsa", "w") as archive:
            for name, content in files.items():
                archive.writestr(name, content)

    def write_record(self, project, stages, schema=1):
        (self.build_dir / project / "build.json").write_text(json.dumps({"schema": schema, "stages": stages}))

    def set_state(self, stage, state, project="demo"):
        record = json.loads((self.build_dir / project / "build.json").read_text())
        record["stages"][stage] = {"state": state}
        self.write_record(project, record["stages"])

    def find(self, **kwargs):
        return find_build(self.out, root=self.root, **kwargs)


@pytest.fixture
def repo(tmp_path):
    return Repo(tmp_path)


def test_find_build(repo):
    repo.add()
    build = repo.find()
    assert (build.project, build.app) == ("demo", "hello")
    assert build.elf == str(repo.elf())
    assert Path(build.bitstream).read_text() == "bits"
    assert Path(build.ps7_init).read_text() == "init"
    assert Path(build.bitstream).is_relative_to(repo.out)


def test_other_build_dir(repo, monkeypatch):
    repo.build_dir = repo.root / "my builds"
    repo.add()
    with pytest.raises(BoardError, match="no build of demo"):
        repo.find()
    monkeypatch.chdir(repo.root)
    assert repo.find(build_dir="my builds").elf == str(repo.elf())


def test_several_projects(repo):
    repo.add("one")
    repo.add("two")
    with pytest.raises(BoardError, match="PROJECT=<name>: one, two"):
        repo.find()
    assert repo.find(project="two").project == "two"
    with pytest.raises(BoardError, match="unknown project 'three'"):
        repo.find(project="three")


def test_several_apps(repo):
    repo.add(apps=("hello", "video"))
    with pytest.raises(BoardError, match="APP=<name>: hello, video"):
        repo.find()
    assert repo.find(app="video").elf == str(repo.elf(app="video"))


def test_no_apps(repo):
    repo.add(apps=())
    with pytest.raises(BoardError, match="none found"):
        repo.find()


@pytest.mark.parametrize("state", ["failed", "running"])
@pytest.mark.parametrize(
    "stage, command",
    [("bitstream", "FLOW=all"), ("platform", "FLOW=sw APP=hello"), ("app:hello", "FLOW=sw APP=hello")],
)
def test_unfinished_stage(repo, stage, command, state):
    repo.add()
    repo.set_state(stage, state)
    with pytest.raises(BoardError) as e:
        repo.find()
    assert f"'{stage}' is not ready ({state})" in str(e.value)
    assert str(e.value).endswith(f"make build PROJECT=demo {command}")


def test_hardware_only_build(repo):
    repo.add()
    repo.write_record("demo", {"bitstream": {"state": "success"}})
    with pytest.raises(BoardError, match="'platform' is not ready"):
        repo.find()


def test_missing_files(repo):
    repo.add()
    repo.elf().unlink()
    with pytest.raises(BoardError, match="hello.elf is missing"):
        repo.find()
    (repo.build_dir / "demo" / "bit" / "demo.xsa").unlink()
    with pytest.raises(BoardError, match="demo.xsa is missing"):
        repo.find()


@pytest.mark.parametrize("files", [{"ps7_init.tcl": ""}, {"a.bit": ""}, {"a.bit": "", "b.bit": "", "ps7_init.tcl": ""}])
def test_unusable_xsa(repo, files):
    repo.add()
    repo.write_xsa("demo", files)
    with pytest.raises(BoardError, match="does not hold one bitstream"):
        repo.find()


def test_unknown_record_format(repo):
    repo.add()
    repo.write_record("demo", {}, schema=2)
    with pytest.raises(BoardError, match="does not know"):
        repo.find()


# Not named "strategy": labgrid treats that name specially and fails without a board file.
@pytest.fixture
def zynq(zynq_env):
    """The strategy from the board file, with everything touching the board replaced."""
    strategy = zynq_env.get_target().get_strategy()
    calls = mock.Mock()
    with (
        mock.patch.object(strategy.target, "activate", calls.activate),
        mock.patch.object(strategy.xsdb, "load_elf", calls.load_elf),
        mock.patch.multiple(strategy, status=type(strategy.status).unknown, files=None, broken=None),
        mock.patch.object(strategy, "calls", calls, create=True),
    ):
        yield strategy


@pytest.fixture(scope="module")
def zynq_env(request):
    # A strategy can be registered only once, so share the environment given with --lg-env.
    return request.config.stash[LABGRID_ENV_KEY] or Environment(str(BOARD_FILE))


def test_strategy_opens_console_before_loading(zynq):
    zynq.set_files("a.elf", "a.bit", "ps7_init.tcl")
    zynq.transition("running")
    assert zynq.calls.mock_calls == [
        mock.call.activate(zynq.console),
        mock.call.activate(zynq.xsdb),
        mock.call.load_elf(filename="a.elf", bitstream="a.bit", ps7_init="ps7_init.tcl"),
    ]


def test_strategy_loads_only_when_files_change(zynq):
    for elf in ("a.elf", "a.elf", "b.elf"):
        zynq.set_files(elf)
        zynq.transition("running")
    assert [c.kwargs["filename"] for c in zynq.calls.load_elf.mock_calls] == ["a.elf", "b.elf"]


def test_strategy_needs_files(zynq):
    with pytest.raises(StrategyError) as e:
        zynq.transition("running")
    assert "set_files" in str(e.value.__cause__)


def test_strategy_does_not_retry_a_failed_load(zynq):
    zynq.calls.load_elf.side_effect = RuntimeError("load failed")
    zynq.set_files("a.elf")
    for _ in range(2):
        with pytest.raises(StrategyError):
            zynq.transition("running")
    zynq.calls.load_elf.assert_called_once()
