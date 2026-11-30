from enum import Enum, auto

class HanoiState(Enum):
    CALIBRATING = auto()
    WAITING_FOR_START = auto()
    RAISING_ARM = auto()
    MOVING_TO_SOURCE = auto()
    MOVING_TO_TARGET = auto()
    LOWERING_FOR_PICKUP = auto()
    MAGNET_ON = auto()
    WAITING_FOR_MAGNET = auto()
    RAISING_WITH_DISC = auto()
    LOWERING_FOR_DROP = auto()
    MAGNET_OFF = auto()
    WAITING_FOR_RELEASE = auto()
    RAISING_AFTER_DROP = auto()
    READY = auto()
    ERROR = auto()
