"""Runs the tpg_vdma application on a real board. Needs a finished build."""

# The application initializes the blocks and returns. This does not check video output.
EXPECTED_LINES = [
    "Hello World app_tpg_vdma_demo!",
    "VDMA initialized successfully!",
    "VTC initialized successfully!",
    "TPG initialized successfully!",
]


def test_startup(start_app):
    console = start_app("tpg_vdma", "app_tpg_vdma_demo")
    for line in EXPECTED_LINES:
        console.expect(line, timeout=10)
