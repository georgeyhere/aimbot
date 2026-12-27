# Dutchman pilot on tpg_vdma

**Intent.** Make aimbot the first real Dutchman consumer: prove a headless
bitstream and XSA build of `tpg_vdma`, and report what works well in Dutchman
and what does not. The feedback is a deliverable, not a by-product.

## Goals
- `make hw PROJECT=tpg_vdma` builds a bitstream and bit-inclusive XSA on Vivado 2026.2.
- `make route` and `make bit` work on their own after a full build.
- The block design matches the checked-in 2025.2 XSA in IP settings,
  connections and address map, or each difference is explained.
- A feedback report covers strengths, defects, friction and missing features, with evidence.

## Not in this pilot
- The bare-metal app. It follows later, through repaired Vitis scripts or Dutchman Phase 4.
- Board tests, video changes, Vivado 2025.2 support.
- Workarounds in aimbot for generic Dutchman defects. Report those instead.

## Approaches
1. **Port the block design script to 2026.2 (chosen).** Smallest change, uses the installed tools.
2. Add 2025.2 to Dutchman. Needs a second Vivado install and an adapter to maintain.
3. Redraw the block design by hand. Risks changing the design.

## Design
- Dutchman is a submodule at `dutchman/`, pinned to `a4563c8` (Phase 2, not yet on its `main`).
- `prj/tpg_vdma/dutchman.toml` carries over part, board, constraints, synthesis options and phys_opt.
- The BD script becomes a clean, non-remote 2026.2 export. The current one stops
  on any version but 2025.2 and would write its BD under Dutchman's logs folder.
- `dutchman.mk` owns the hardware targets; both Makefiles define `project` and
  `clean`. The `vitis_*` targets stay. The old Vivado scripts go only after the build is qualified.
- `prj/tpg_vdma/tpg_vdma.xsa` stays unchanged as the reference, and as the app's input for now.

## Left to the builder
File comments, README wording, and how the comparison is scripted.
