"""Release temporary hosted inference allocations without changing model outputs."""

import ctypes
import gc
import os
import sys

HOSTED = os.getenv("RENDER") == "true"
_trim = None
if HOSTED and sys.platform.startswith("linux"):
    try:
        _trim = ctypes.CDLL(None).malloc_trim
        _trim.argtypes = [ctypes.c_size_t]
        _trim.restype = ctypes.c_int
    except (AttributeError, OSError):
        pass


def release_hosted_memory(collect=False):
    if not HOSTED:
        return
    if collect:
        gc.collect()
    if _trim is not None:
        _trim(0)
