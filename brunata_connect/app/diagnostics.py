"""Supervisor collects stdout. Only emit fixed messages and non-personal metadata."""

import logging
import sys
import time
from contextvars import ContextVar

run_id = ContextVar("run_id", default="-")
log = logging.getLogger("brunata")
log.propagate = False


def configure():
    stream = logging.StreamHandler(sys.stdout)
    fmt = logging.Formatter(
        "%(asctime)sZ %(levelname)s [BRUNATA %(run)s] %(message)s", "%Y-%m-%dT%H:%M:%S"
    )
    fmt.converter = time.gmtime
    stream.setFormatter(fmt)

    def attach_run(record):
        record.run = run_id.get()
        return True

    stream.addFilter(attach_run)
    log.handlers[:] = [stream]
    log.setLevel(logging.INFO)
