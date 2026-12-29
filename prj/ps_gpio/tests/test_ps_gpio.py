"""Smoke test: runs both ps_gpio applications on a real board. Needs a finished build."""

import pytest


@pytest.mark.parametrize(
    "app, line",
    [
        ("uart_hello", "Hello from the Zybo Z7-20 Cortex-A9!"),
        # Printed once the GPIO block is initialized. This does not check the LEDs themselves.
        ("led_chase", "Cycling through the four Zybo LEDs"),
    ],
)
def test_startup(start_app, app, line):
    start_app("ps_gpio", app).expect(line, timeout=10)
