"""Tests for selftest.py that need no board."""

import pytest
from selftest import check_report

GOOD = "\r\nboot noise\r\n[PASS] lock: 0 of 9 samples\r\n[PASS] frame-rate: 60.00 Hz\r\n"
EXPECTED = ["lock", "frame-rate"]


def test_accepts_a_complete_report():
    check_report(GOOD, 2, 2, EXPECTED)


@pytest.mark.parametrize(
    "report, passed, run, problem",
    [
        (GOOD.replace("[PASS] lock", "[FAIL] lock"), 1, 2, "lock failed: 0 of 9 samples"),
        (GOOD.split("[PASS] frame-rate")[0], 1, 1, "frame-rate was not reported"),
        ("", 0, 0, "lock was not reported"),
        (GOOD + "[PASS] extra: x\r\n", 3, 3, "extra is not an expected check"),
        (GOOD + "[PASS] lock: x\r\n", 3, 3, "more than once"),
        (GOOD, 1, 2, "does not match the report"),
    ],
)
def test_rejects(report, passed, run, problem):
    with pytest.raises(AssertionError, match=problem):
        check_report(report, passed, run, EXPECTED)
