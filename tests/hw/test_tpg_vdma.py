"""Runs the tpg_vdma application on a real board. Needs a finished build."""

import pytest

# The application initializes the blocks and returns. This does not check video output.
EXPECTED_LINES = [
    "Hello World app_tpg_vdma_demo!",
    "VDMA initialized successfully!",
    "VTC initialized successfully!",
    "TPG initialized successfully!",
]


# The parameter puts the application name in the test ID, which APP=<name> selects by.
@pytest.mark.parametrize("app", ["app_tpg_vdma_demo"])
def test_startup(start_app, app):
    console = start_app("tpg_vdma", app)
    for line in EXPECTED_LINES:
        console.expect(line, timeout=10)
