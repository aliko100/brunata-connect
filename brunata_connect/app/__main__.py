import os

from aiohttp import web

from .server import create

os.umask(0o077)
web.run_app(
    create("/data/brunata/connect.sqlite"), port=8099, host="0.0.0.0", access_log=None
)
