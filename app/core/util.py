import time
import math
import os
import sys
from threading import Lock

import logging
logger = logging.getLogger("util")

class Seeker:
    """Helper class for walking through byte arrays"""

    def __init__(self, buf: bytearray | bytes, starting_offset=0):
        self.buf = bytes(buf)
        self.limit = len(self.buf)  # first out-of-bound index, length of buffer.
        self.pos = min(starting_offset, self.limit)           # next index to read.

    def get_one(self, on_overflow: Exception = None) -> bytes:
        return self.get_range(1, on_overflow=on_overflow)

    def get_range(self, length: int, on_overflow: Exception = None) -> bytes:
        new_index: int = self.pos + length

        self._handle_limit_error(new_index, on_overflow)

        data: bytes = self.buf[self.pos:new_index]
        self.pos = new_index
        return data

    def skip_to(self, offset):
        self.pos = min(offset, self.limit)

    def remaining(self) -> int:
        return self.limit - self.pos

    def _handle_limit_error(self, new_index, on_overflow):
        if self.pos >= self.limit:
            logger.debug(f"Seeker already fully used: {self.pos} exceeded [0 -> {self.limit}]")
            if on_overflow is not None:
                raise on_overflow
            else:
                raise self._get_default_range_error(new_index)

        if new_index > self.limit:
            logger.debug(f"Seeker expected to overflow: {new_index} exceeded [0 -> {self.limit}]")
            if on_overflow is not None:
                raise on_overflow
            else:
                raise self._get_default_range_error(new_index)

    def _get_default_range_error(self, new_index) -> IndexError:
        return IndexError(f"Index {new_index} out of range [0 -> {self.limit}]")

class LockHolder[T]:

    def __init__(self, starting_val: T):
        self.val: T = starting_val
        self.lock = Lock()

    def get(self) -> T:
        self.lock.acquire()
        obtained = self.val
        self.lock.release()
        return obtained

    def set(self, new_val: T) -> T:
        self.lock.acquire()
        self.val = new_val
        self.lock.release()
        return new_val

    def get_unsafe(self) -> T:
        return self.val

    def set_unsafe(self, new_val: T) -> T:
        self.val = new_val
        return new_val

'''Returns the current unix timestamp (seconds)'''
def unix_now() -> int:
    return int(math.floor(time.time()))

def readable_timestamp() -> str:
    return time.strftime("%Y%m%d-%H%M%S")

def configure_logger(log_path):
    os.makedirs(os.path.dirname(log_path), exist_ok=True)

    existing_log_user = False

    if os.path.exists(log_path):
        timestamp: str = readable_timestamp()
        try:
            os.rename(log_path, f"{log_path[:-4]}+{timestamp}.log.old")
        except PermissionError:
            existing_log_user = True

    logging.basicConfig(
        level=logging.DEBUG,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler(log_path)
        ]

    )

    if existing_log_user:
        logger.warning("Log already open - appending on to existing log for new process")