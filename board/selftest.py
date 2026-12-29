"""Read the report that a self-testing application prints on its console.

Each check is one line, "[PASS] name: details" or "[FAIL] name: details". The last
line is "Self-test finished: <passed> of <run> checks passed".
"""

import re

FINISHED = r"Self-test finished: (\d+) of (\d+) checks passed\r?\n"


def check_report(report, passed, run, expected):
    """Fail unless the report has exactly the expected checks and all of them passed."""
    lines = re.findall(r"^\[(PASS|FAIL)\] ([\w-]+): (.*?)\r?$", report, re.MULTILINE)
    names = [name for _, name, _ in lines]
    problems = [f"{name} failed: {details}" for result, name, details in lines if result == "FAIL"]
    problems += [f"{name} was not reported" for name in expected if name not in names]
    problems += [f"{name} is not an expected check" for name in names if name not in expected]
    if len(set(names)) != len(names):
        problems.append("a check was reported more than once")
    if (passed, run) != (sum(result == "PASS" for result, _, _ in lines), len(lines)):
        problems.append(f"the last line says {passed} of {run} passed, which does not match the report")
    assert not problems, "\n".join(["self-test failed", *problems])
