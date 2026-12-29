"""labgrid strategy for bare-metal applications on Zynq-7000 boards."""

import enum

import attr

from labgrid import step, target_factory
from labgrid.strategy import Strategy, StrategyError, never_retry


class Status(enum.Enum):
    unknown = 0
    running = 1


@target_factory.reg_driver
@attr.s(eq=False)
class ZynqStrategy(Strategy):
    """Load and start an application, with the console open from the beginning.

    Call set_files(), then transition("running"). "running" means that the
    application was started, not that it works: check the console for that.
    """

    bindings = {
        "xsdb": "XSDBDriver",
        "console": "ConsoleProtocol",
    }

    status = attr.ib(default=Status.unknown)

    def __attrs_post_init__(self):
        super().__attrs_post_init__()
        self.files = None

    def set_files(self, elf, bitstream=None, ps7_init=None):
        """Choose what to load. Different files make the next transition load again."""
        files = {"filename": elf, "bitstream": bitstream, "ps7_init": ps7_init}
        if files != self.files:
            self.files = files
            self.status = Status.unknown

    @never_retry
    @step(args=["status"])
    def transition(self, status, *, step):  # pylint: disable=redefined-outer-name
        if not isinstance(status, Status):
            status = Status[status]
        if status == Status.unknown:
            raise StrategyError(f"can not transition to {status}")
        if status == self.status:
            step.skip("nothing to do")
            return
        if self.files is None:
            raise StrategyError("no files to load, call set_files() first")

        # Open the console first, so that the application's first line is not lost.
        self.target.activate(self.console)
        self.target.activate(self.xsdb)
        self.xsdb.load_elf(**self.files)
        self.status = status
