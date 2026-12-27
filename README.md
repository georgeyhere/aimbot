# aimbot

Monorepo for computer vision projects on Zynq 7000 (Digilent Zybo Z7-20).

## Requirements

* Linux, GNU Make, Python 3.11+ (or Python 3.10 with `tomli`)
* **Vivado 2026.2** for hardware builds and hardware checks/previews (via Dutchman)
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

Create `setup.env` in the repository root pointing to your Vivado 2026.2 installation (`setup.env` is git-ignored):

```bash
cat > setup.env <<'EOF'
source "/path/to/Xilinx/2026.2/Vivado/settings64.sh"
EOF
```

Source it in each new shell before running checks or hardware builds:

```bash
source ./setup.env
```

### 2. List, check, and build

`tpg_vdma` is the only project, so `PROJECT=tpg_vdma` is optional.

```bash
make list              # list discovered projects (no Xilinx tools needed)
make check GOAL=hw     # validate config, workspace, and Vivado 2026.2 path
make hw DRYRUN=1       # preview all stages and outputs without writing or launching Vivado
make hw                # run all enabled stages in one Vivado session
```

### 3. Run a single stage

Individual stage targets run a single stage in a fresh Vivado process using the previous stage's recorded result (or `DCP=<file>` for `opt` onward):

```bash
make project
make synth
make opt
make place
make phys_opt
make route
make bit
```

`phys_opt` is enabled in `prj/tpg_vdma/dutchman.toml`.

### 4. Outputs

Generated artifacts land under `build/tpg_vdma/` (git-ignored):

* Bitstream: `build/tpg_vdma/bit/tpg_vdma_bd_wrapper.bit`
* Bit-inclusive XSA: `build/tpg_vdma/bit/tpg_vdma.xsa`
* Metadata-only early XSA (written by `project`): `build/tpg_vdma/xsa/early.xsa`
* Stage checkpoints and reports: `build/tpg_vdma/<stage>/`
* Logs and run drivers: `build/tpg_vdma/logs/<run-id>/` and `build/tpg_vdma/scripts/<run-id>/`

Use `DUTCHMAN_BUILD_DIR=<dir>` to keep a separate build root.

### 5. Clean

```bash
make clean DRYRUN=1    # preview removals
make clean             # remove Dutchman-owned outputs under build/tpg_vdma/
```

## Application (Vitis, legacy flow)

The bare-metal application still uses the older Vitis scripts with the checked-in Vivado 2025.2 XSA (`prj/tpg_vdma/tpg_vdma.xsa`), not the Dutchman-generated XSA.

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

