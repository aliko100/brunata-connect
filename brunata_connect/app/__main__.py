import os

from aiohttp import web

from .diagnostics import configure, log
from .server import create

configure()
log.info("BRUNATA Connect 0.1.2 startet. Zeitangaben in UTC.")
os.umask(0o077)
web.run_app(
    create("/data/brunata/connect.sqlite"),
    port=8099,
    host="0.0.0.0",
    access_log=None,
    print=None,
)
