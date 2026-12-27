# Dutchman pilot feedback

Pilot of [Dutchman](https://github.com/georgeyhere/dutchman) at `a4563c8` on
`tpg_vdma` (Zybo Z7-20, Vivado 2026.2), 2026-12-26. One project on one machine,
hardware build only. Repeated on 2026-12-27 at `43d5dec` and then `c0e418b`, the pinned
version; file references are to `c0e418b` of the Dutchman repository.

## Repeats at `43d5dec` and `c0e418b`

The stage-module refactor (Dutchman PR #5) and the package rename (PR #6) needed no
change to aimbot's Makefile or `dutchman.toml`. The generated Tcl is identical apart
from `Generator:` comments. A clean `make hw` passed at both versions (638 s and
610 s), and `make route` and `make bit` passed on their own. Timing and the
bitstream payload match the first pilot. The repeats had no independent review.

- **Better:** each stage has its own Python module, so the Tcl is easier to trace.
  An unqualified Vivado version now warns once and continues, while a version that
  does not match the installation still stops.
- **Fixed:** the incorrect `make clean` statement (part of F2) is gone. The preview
  is shorter (40 lines, was 46), and Getting started has a step-by-step first build.
- **Corrected:** E6 is now a confirmed difference between `make hw` and `make bit`.
- **Still open:** everything else below.

## Result

Dutchman built the bitstream and XSA from a clean start in 596 s. `make route`
and `make bit` then worked on their own, and route timing was identical. The block
design, address map and PS setup match the checked-in 2025.2 XSA. An
independent review accepted the evidence.

The design misses timing: setup by 0.006 ns in `v_tpg_0`, and pulse width by
0.489 ns on the rgb2dvi serial clock. The pulse-width miss comes from the
design's clocking, not from Dutchman. No board test was done.

**Verdict:** ready to use for this project's hardware builds, provided you read
the timing report yourself until F4 is fixed.

## What works well

- **Adoption is small.** A two-line Makefile include and one 24-line
  `dutchman.toml` replaced 472 lines of Tcl. The Vitis targets kept working beside it.
- **Checks and previews are safe.** They verify the Vivado version without
  launching it, write nothing, and ran safely during a live build.
- **Errors help.** Config mistakes are reported together with "did you mean"
  hints. A wrong project name lists the valid ones. A missing earlier stage names the command to run.
- **Stages can be rerun alone**, and the preview shows which earlier run each one uses.
- **Generated Tcl and logs are easy to follow.** A reviewer could trace each
  product to its run by hash. The docs were good enough to reproduce the project stage by hand.

## What to fix

| ID | Problem | Impact | Suggested change |
| --- | --- | --- | --- |
| **F4** | Only WNS and WHS are parsed and shown (`dutchman/vivado/reports.py:7`, `dutchman/vivado/run.py:388`) | A build failing only on pulse width looks clean | Parse WPWS from the same row; print timing met or not met |
| **F1** | `check failed.` prints before the reason in merged logs (`dutchman/cli.py:169`) | Confusing CI logs | Flush stdout first |
| **F2** | `docs/configuration.md` says each repository folder must exist, but a missing `boards` folder is ignored when nothing uses it | Wrong expectations | Correct the page; warn when `boards` is ignored |
| **F3** | Small message problems: extra "declares no rtl" error, no project named in the version error, `make list` ignores an unknown `PROJECT`, `goal all` shown before `make all` exists | Minor | Tidy together |
| **F5** | Typo in the `DRYRUN=1` row of `docs/getting-started.md`: "file changesned steps" | Minor | Correct the text |

## What to add or improve

| ID | Problem | Impact | Suggested change |
| --- | --- | --- | --- |
| **E1** | `check` and the preview pass exported block design scripts that cannot work (`dutchman/shared/config.py:315`) | aimbot's original script passed both, but targets the wrong Vivado version and an output folder outside the project | Read the script header; report a version mismatch or remote BD flow |
| **E6** | Rerunning `make bit` alone removes the board identity from the final XSA; `make hw` keeps it. Both omit the top-module name that `early.xsa` has. The standalone script opens a checkpoint without setting the board (`dutchman/vivado/bitstream.py:46`) | The same target output differs by how it was built; may affect Vitis | Set the board before exporting, then test both XSAs with Vitis |
| **E7** | `make hw` is silent for its whole run, and no stage times are recorded | Cannot tell progress from a hang | Print one line per stage; record durations |
| **E2** | No guide for a repository that already has a Makefile | Adopters must read `dutchman.mk` to find the names it owns | Add a short migration section |
| **E3** | The preview takes 40 lines for one project and repeats absolute paths and the reason | Hard to scan | Relative paths; print the reason once |
| **E4** | The correct `write_bd_tcl` form is only on a page marked as a proposal; remote exports are not mentioned | Easy to export a script that fails | Move it to `configuration.md` |
| **E5** | Getting started does not say what bare `make` does or link a minimal manifest | Slower first use | Add both |
| **E8** | The project record lists only `dutchman.toml`, not the BD script or constraints | A build from uncommitted files cannot be tied to its sources | Include in Phase 3 content evidence |
| **E9** | The bitstream is written twice (about 16 s here), and one session log is copied into seven folders | Minor time and storage | Share the log; review whether one write is enough |

## Suggested order

1. F4, then E1: both let a bad result or input look good.
2. E6, before the app build depends on the XSA.
3. E7 and F1: small changes that help every run.
4. The documentation items together: F2, F5, E2, E4, E5.
5. E3, E9 and F3 as polish. E8 belongs with Phase 3.

The live list is in the Dutchman datashard, page "Dutchman enhancement and fixes list".
