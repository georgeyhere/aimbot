# aimbot

Monorepo for computer vision projects on Zynq 7000 (Digilent Zybo Z7-20).

## Requirements

* Linux, GNU Make, Python 3.11+ (or Python 3.10 with `tomli`)
* **Vivado 2026.2** and **Vitis 2026.2** for hardware and application builds (via Dutchman)

## Cloning

This repository uses git submodules (`digilent/vivado-boards`, `digilent/vivado-library`, and `dutchman`). Clone with `--recursive`, or initialize them afterwards:

```bash
git submodule update --init --recursive
```

## Projects

### `tpg_vdma`
Shows colour bars on HDMI at 1280x720, 60 Hz, using the Xilinx TPG, VDMA and VTC IP and Digilent's RGB2DVI IP. The firmware then tests the video path, which makes this the repository's main hardware check. Configuration lives in `prj/tpg_vdma/dutchman.toml`.

### `ps_gpio`
Smoke test for the build tools and the board: a serial greeting (`uart_hello`) and an LED chaser (`led_chase`). It builds the Zybo example that ships with Dutchman; only `prj/ps_gpio/dutchman.toml` is ours.

## Hardware Build (Dutchman)

> **Status:** The Vivado 2026.2 build meets timing (WNS `0.216 ns`, pulse width `0.538 ns`), and its self-test passes on a Zybo Z7-20. After changing the hardware, check `build/tpg_vdma/route/route_timing.rpt`, because Dutchman's summary does not show pulse-width slack. A full build takes about 11 minutes, with memory use peaking near 12 GB.

### 1. Create and source `setup.env`

Create `setup.env` in the repository root pointing to your Vivado and Vitis 2026.2 installations (`setup.env` is git-ignored):

```bash
cat > setup.env <<'EOF'
source "/path/to/Xilinx/2026.2/Vivado/settings64.sh"
source "/path/to/Xilinx/2026.2/Vitis/settings64.sh"
EOF
```

Source it in each new shell before building:

```bash
source ./setup.env
```

Dutchman runs whichever `vivado` and `vitis` are on `PATH` and does not compare them with the versions in `dutchman.toml`. The block design script needs Vivado 2026.2.

### 2. List, preview, and build

Name the project with `PROJECT=<name>` in every command that uses one. The commands below use `tpg_vdma`; use `PROJECT=ps_gpio` for the other one. If you leave it out, the Makefile uses `tpg_vdma`.

```bash
make list                              # list projects and any problems in their dutchman.toml
make build PROJECT=tpg_vdma DRYRUN=1   # preview stages and outputs without writing or launching tools
make build PROJECT=tpg_vdma            # hardware: project through bitstream
make build PROJECT=tpg_vdma FLOW=all   # hardware and application
make help                              # every target and flag
```

Without `FLOW=` or a stage range, `make build` repeats the last selection saved for that project by `make generate` or `make build`.

### 3. Run part of the hardware flow

`START=` and `STOP=` choose an inclusive range from `project synth opt place phys_opt route bit`:

```bash
make build PROJECT=tpg_vdma FLOW=hw STOP=synth
make build PROJECT=tpg_vdma FLOW=hw START=route STOP=bit
```

`phys_opt` is enabled in `prj/tpg_vdma/dutchman.toml`.

### 4. Outputs

Generated artifacts land under `build/tpg_vdma/` (git-ignored):

* Bitstream: `bit/tpg_vdma_bd_wrapper.bit`
* Bit-inclusive XSA: `bit/tpg_vdma.xsa`
* Metadata-only XSA used for the application: `xsa/early.xsa`
* Application: `vitis/app_tpg_vdma_demo/build/app_tpg_vdma_demo.elf`
* Stage checkpoints and reports: `<stage>/`
* Generated scripts: `scripts/build.tcl` and `scripts/build.py`
* Logs from the latest build only: `logs/`

Use `BUILD_DIR=<dir>` to keep a separate build root.

### 5. Clean

```bash
make clean PROJECT=tpg_vdma DRYRUN=1   # preview removals
make clean PROJECT=tpg_vdma            # remove Dutchman-owned outputs under build/tpg_vdma/
```

## Application Build (Dutchman)

The bare-metal application is declared in `[platform]` and `[apps.app_tpg_vdma_demo]` in `prj/tpg_vdma/dutchman.toml`. It needs only the early XSA, so it can be built without waiting for synthesis:

```bash
make build PROJECT=tpg_vdma FLOW=all STOP=project   # export the XSA, then build the application
make build PROJECT=tpg_vdma FLOW=sw                 # rebuild the application after editing its source
```

It starts the video, tests it and prints a report on the USB serial console (115200 baud). See [Example: `tpg_vdma`](#example-tpg_vdma).

## Running on a board

These commands load a finished build onto a Zybo Z7-20 connected over USB. They use [labgrid](https://labgrid.readthedocs.io/) and never build anything themselves. Nothing is written to flash, so the application is gone after a reset or power cycle.

On Linux, the board needs AMD's cable udev rules, and your user needs access to its serial port (usually the `dialout` group).

### Smoke test: `ps_gpio`

Start here with a new board or machine. Connect the Zybo's USB port (`PROG/UART`), switch the board on, and run these from the repository root:

```bash
source ./setup.env                                         # puts vivado, vitis and xsdb on PATH
make hw-setup                                              # once: install labgrid into .venv
make build PROJECT=ps_gpio FLOW=all                        # about 5 minutes
make hw-test PROJECT=ps_gpio                               # load both applications, check their output
make hw-test PROJECT=ps_gpio APP=led_chase INTERACTIVE=1   # watch the four LEDs light up in turn
```

`make hw-test` loads each application, checks its console output and exits. With `INTERACTIVE=1` it loads one application and shows its console until Ctrl-C, so choose with `APP=uart_hello` or `APP=led_chase`. The check covers only the console, so look at the board to confirm the LEDs.

### Example: `tpg_vdma`

With the same setup done:

```bash
make build PROJECT=tpg_vdma FLOW=all          # build the bitstream and application, about 12 minutes
make hw-test PROJECT=tpg_vdma                 # load both and check the self-test report
make hw-test PROJECT=tpg_vdma INTERACTIVE=1   # load both and show the report
```

The application starts the video and then checks it:

```text
app_tpg_vdma_demo is running. Ctrl-C closes the console and leaves it running.
tpg_vdma self-test: 1280x720 at 60 Hz
[PASS] start: TPG, VDMA and VTC configured
[PASS] running: timing generator active, 283 frames written to memory
[PASS] lock: video output unlocked in 0 of 2555030 samples
[PASS] frame-rate: 59.99 Hz to HDMI
[PASS] frames: wrong pixels per buffer: 0, 0, 0
[PASS] vdma-errors: write 0x0, read 0x0
Self-test finished: 6 of 6 checks passed
```

| Check | Passes when |
|---|---|
| `start` | the TPG, VDMA and VTC accept their configuration |
| `running` | the timing generator is active and frames reach memory |
| `lock` | the video output stays locked to the timing generator |
| `frame-rate` | frames leave for HDMI at 60 Hz, within 0.3 Hz |
| `frames` | every pixel of all three frame buffers is correct |
| `vdma-errors` | the VDMA reports no errors |

`make hw-test` fails if a check fails, is missing or never finishes. The self-test cannot see the HDMI cable or the display, so connect one and look for the bars after changing the video hardware: white, yellow, cyan, green, magenta, red, blue, black. The video keeps running until the board is reset.

After editing the application in `prj/tpg_vdma/sw/app_tpg_vdma/src/`, rebuild only that and run it again:

```bash
make build PROJECT=tpg_vdma FLOW=sw
make hw-test PROJECT=tpg_vdma
```

### Debugging

Use `DEBUG=1` to stop at `main` and open an `xsdb` prompt. It implies `INTERACTIVE=1`:

```bash
make hw-test PROJECT=tpg_vdma DEBUG=1
```

```text
xsdb% bt               # show where the processor stopped
xsdb% nxt              # step over one source line
xsdb% con              # continue
xsdb% exit
```

The console goes to `build/board/tpg_vdma-console.log`. Follow it from another terminal with `tail -f`.

### Options and limits

* `PROJECT=<name>` and `APP=<name>` choose what to load. `BUILD_DIR=<dir>` uses another build root.
* `BOARD=<file>` selects another board file. `board/zybo.yaml` explains when you need one.
* `INTERACTIVE=1` only shows output; it does not send what you type to the application.
* Dutchman does not record which hardware an application was built for. After changing the hardware, rebuild both with `FLOW=all`.
* While in use, `xsdb` starts a debug server that other machines on the network can reach. Use a trusted network.
* labgrid comes from [a fork](https://github.com/georgeyhere/labgrid/tree/xsdb-driver) that adds a driver for `xsdb`.

### Adding tests

Each project keeps its hardware tests in `prj/<name>/tests/`, and `make hw-test PROJECT=<name>` runs them. Name the files `test_<name>*.py`, because pytest needs file names that differ between projects. The `start_app` fixture in `conftest.py` loads an application and returns its console. For firmware that tests itself, `board/selftest.py` reads the report format shown above.

Tests that need no board are in `board/tests/` and run with `.venv/bin/python -m pytest`.
