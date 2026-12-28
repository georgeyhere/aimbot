# aimbot

Monorepo for computer vision projects on Zynq 7000 (Digilent Zybo Z7-20).

## Requirements

* Linux, GNU Make, Python 3.11+ (or Python 3.10 with `tomli`)
* **Vivado 2026.2** and **Vitis 2026.2** for hardware and application builds (via Dutchman)
* **Vitis 2025.2** for the existing bare-metal application scripts (see [Application (Vitis, legacy flow)](#application-vitis-legacy-flow))

## Cloning

This repository uses git submodules (`digilent/vivado-boards`, `digilent/vivado-library`, and `dutchman`). Clone with `--recursive`, or initialize them afterwards:

```bash
git submodule update --init --recursive
```

## Projects

### `tpg_vdma`
Hardware design and firmware demonstrating Xilinx VDMA, VTC, and TPG IP with HDMI output via Digilent RGB2DVI IP. Configuration lives in `prj/tpg_vdma/dutchman.toml`.

## Hardware Build (Dutchman)

> **Status:** The Vivado 2026.2 build completes and produces the bitstream and XSA, but timing is not met (WNS `-0.006 ns` in `v_tpg_0`; pulse width `-0.489 ns` on the `rgb2dvi` 600 MHz serial clock), and the output has not been tested on a board. Do not treat the generated bitstream as ready for hardware. Check `build/tpg_vdma/route/route_timing.rpt` after routing, because Dutchman's summary does not show pulse-width slack. A full build took about 10 minutes on the pilot host, with memory use peaking near 12 GB (summed RSS across the Vivado processes, so shared pages may be counted more than once).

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

`tpg_vdma` is the only project, so `PROJECT=tpg_vdma` is optional.

```bash
make list                  # list projects and any problems in their dutchman.toml
make build DRYRUN=1        # preview stages and outputs without writing or launching tools
make build                 # hardware: project through bitstream
make build FLOW=all        # hardware and application
make help                  # every target and flag
```

A plain `make build` repeats the last selection saved by `make generate` or `make build`. Pass `FLOW=` or a stage range to change it.

### 3. Run part of the hardware flow

`START=` and `STOP=` choose an inclusive range from `project synth opt place phys_opt route bit`:

```bash
make build FLOW=hw STOP=synth
make build FLOW=hw START=route STOP=bit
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
make clean DRYRUN=1    # preview removals
make clean             # remove Dutchman-owned outputs under build/tpg_vdma/
```

## Application Build (Dutchman)

The bare-metal application is declared in `[platform]` and `[apps.app_tpg_vdma_demo]` in `prj/tpg_vdma/dutchman.toml`. It needs only the early XSA, so it can be built without waiting for synthesis:

```bash
make build FLOW=all STOP=project    # export the XSA, then build the application
make build FLOW=sw                  # rebuild the application after editing its source
```

It has been compiled and linked, but not run on a board.

## Application (Vitis, legacy flow)

The older Vitis scripts are kept for reference. They use the checked-in Vivado 2025.2 XSA (`prj/tpg_vdma/tpg_vdma.xsa`), and `make build FLOW=sw` replaces them.

Both `setup.sh` and `scripts/vitis/build_app.sh` contain machine-specific paths:

* `setup.sh` hardcodes `/tools/Xilinx/2025.2/...`.
* `scripts/vitis/build_app.sh` hardcodes `/home/george/repos/aimbot/lib/...`.

Update those paths for your machine before running the legacy Vitis targets:

```bash
source ./setup.sh
make vitis_init PROJECT=tpg_vdma
make vitis_build PROJECT=tpg_vdma APP=app_tpg_vdma_demo
```

The workspace is created at `lib/tpg_vdma_vitis`.

