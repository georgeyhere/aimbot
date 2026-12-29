import pytest


def pytest_addoption(parser):
    parser.addoption("--build-dir", help="Dutchman build root for hardware tests (default: build)")


@pytest.fixture
def start_app(target, request, tmp_path):
    """Load and start a finished build on the board, and return its console."""
    from board import find_build

    def start(project, app):
        build = find_build(tmp_path, project, app, request.config.getoption("build_dir"))
        strategy = target.get_strategy()
        strategy.set_files(build.elf, build.bitstream, build.ps7_init)
        strategy.transition("running")
        return strategy.console

    return start
