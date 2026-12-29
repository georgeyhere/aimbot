"""Runs the tpg_vdma self-test on a real board. Needs a finished build.

This does not cover the HDMI cable or the display.
"""

import pytest
from selftest import FINISHED, check_report

CHECKS = ["start", "running", "lock", "frame-rate", "frames", "vdma-errors"]


# The parameter puts the application name in the test ID, which APP=<name> selects by.
@pytest.mark.parametrize("app", ["app_tpg_vdma_demo"])
def test_video(start_app, app):
    console = start_app("tpg_vdma", app)
    console.expect("tpg_vdma self-test: ", timeout=10)
    # The slowest failing run takes about 7 s.
    _, report, match, _ = console.expect(FINISHED, timeout=20)
    report = report.decode(errors="replace")
    print(report)
    check_report(report, int(match[1]), int(match[2]), CHECKS)
