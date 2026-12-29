# Dutchman pilot feedback

Pilot of [Dutchman](https://github.com/georgeyhere/dutchman) on `tpg_vdma` (Zybo
Z7-20, Vivado and Vitis 2026.2). One project on one machine. The `1d3e1cc` bitstream
and application start correctly on the board; HDMI output is untested.
File references are to Dutchman `1d3e1cc`, the version tested here most recently.

## Result at `1d3e1cc`

One command, `make build FLOW=all`, built the bitstream, XSA and bare-metal
application from a clean start in 689 s. Timing and bitstream contents match every
earlier version tested. Starting at `route` and at `bit` on their own also worked.

| Version | Date | Hardware build | Application |
| --- | --- | --- | --- |
| `a4563c8` | 2026-12-26 | 596 s | not supported |
| `43d5dec` | 2026-12-27 | 638 s | not supported |
| `c0e418b` | 2026-12-27 | 610 s | not supported |
| `1d3e1cc` | 2026-12-28 | 689 s, application included | built and linked |

An independent review accepted the first pilot. The later runs had none.

The design misses timing: setup by 0.006 ns in `v_tpg_0`, and pulse width by
0.489 ns on the rgb2dvi serial clock. The pulse-width miss comes from the design's
clocking, not from Dutchman.

**Verdict:** ready to use for this project's hardware and application builds. Read
the timing report yourself until F4 is fixed, and check which tools are on `PATH`.

## What works well

- **The application needed about ten lines of TOML.** Dutchman exports an early XSA,
  so an ELF is ready in 86 s without waiting for synthesis.
- **Application rebuilds are quick and safe.** An edit rebuilt in 14 s, against 50 s
  from scratch. A compile error fails the build and removes the old ELF.
- **Migration errors are clear.** The renamed Makefile variable stopped with the exact
  change to make. Obsolete and misspelled settings get similar help.
- **The Make interface is smaller.** `build` with `FLOW`, `START` and `STOP` replaces a
  target per stage, and `make help` lists everything.
- **Vivado and Vitis output is shown live**, so a long build no longer looks stuck.
- **One readable script per tool.** `build.tcl` and `build.py` can each be read in full.

## What to fix

| ID | Problem | Impact | Suggested change |
| --- | --- | --- | --- |
| **F4** | Only WNS and WHS are parsed and shown (`dutchman/vivado/reports.py:7`, `dutchman/vivado/run.py:265`) | A build failing only on pulse width looks clean | Parse WPWS from the same row; print timing met or not met |
| **E6** | Building `bit` on its own removes the board identity from the final XSA; a full build keeps it. The application built from either XSA is identical, so the effect is small | The same output differs by how it was built | Set the board before exporting |
| **F2** | `docs/configuration.md` says each repository folder must exist, but a missing `boards` folder is ignored when nothing uses it | Wrong expectations | Correct the page; warn when `boards` is ignored |
| **F3** | An unmatched source pattern also reports "declares no rtl"; `make list` ignores an unknown `PROJECT` | Minor | Tidy together |

## What to add or improve

| ID | Problem | Impact | Suggested change |
| --- | --- | --- | --- |
| **E1** | The preview passes exported block design scripts that cannot work | aimbot's original script passed, but targets the wrong Vivado version and an output folder outside the project | Read the script header; report a version mismatch or remote BD flow |
| **E8** | `build.json` records only state, run links and file sizes. Earlier versions also kept the git revision, tool version, file hashes and past logs | A bitstream cannot be tied to its sources or tool | Record at least the git revision and tool version per run |
| **E7** | No stage durations are recorded | Slow stages are hard to spot | Record start and end times |
| **E2** | No guide for a repository that already has a Makefile | Adopters must read `dutchman.mk` to find the names it owns | Add a short migration section |
| **E3** | The preview still repeats long absolute paths | Hard to scan | Print paths relative to the build folder |
| **E4** | The correct `write_bd_tcl` form is only on a page marked as a proposal; remote exports are not mentioned | Easy to export a script that fails | Move it to `configuration.md` |
| **E5** | Getting started does not link a minimal manifest | Slower first use | Add the link |
| **E9** | The bitstream is written twice (about 16 s here) | Minor time | Review whether one write is enough |

## Closed since the first pilot

- **F1**, check output in the wrong order: `make check` is gone.
- **F5**, a typo in Getting started: corrected.
- **E7**, silent builds: output is now live. Only durations remain.
- **E9**, one log copied into seven folders: only the latest log is kept.
- **F6**, tool versions in `dutchman.toml` not compared with the tools on `PATH`: intended.
  The shell selects the tools. An optional one-line mismatch warning would still help.
- Part of **F2**, the wrong `make clean` statement: removed.

## Suggested order

1. F4 and E1: each lets a bad result or input look good.
2. E8, before any bitstream is released or archived.
3. E6, then the documentation items: F2, E2, E4 and E5.
4. E3, E7, E9 and F3 as polish.

The live list is in the Dutchman datashard, page "Dutchman enhancement and fixes list".
