from dataclasses import dataclass


@dataclass(frozen=True)
class DftpSequenceStatus:
    running: bool
    executed_steps: int