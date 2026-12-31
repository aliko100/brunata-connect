"""Announce the read-only local device to Home Assistant via Supervisor."""

import asyncio
import os
import secrets
from uuid import UUID

from aiohttp import ClientError, ClientSession, ClientTimeout

from .diagnostics import log

URL = "http://supervisor/discovery"


class Discovery:
    def __init__(self, db):
        self.db = db
        self.state = "idle"
        self.job = None

    def start(self):
        if self.job and not self.job.done():
            return
        supervisor_token = os.environ.get("SUPERVISOR_TOKEN")
        if not supervisor_token:
            self.state = "error"
            return
        key = self.db.get("device_token")
        if not key:
            key = secrets.token_urlsafe(24)
            self.db.put(device_token=key)
        self.state = "connecting"
        self.job = asyncio.create_task(self._announce(supervisor_token, key))

    async def _announce(self, supervisor_token, key):
        try:
            async with ClientSession(timeout=ClientTimeout(total=8)) as client:
                async with client.post(
                    URL,
                    headers={"Authorization": "Bearer " + supervisor_token},
                    json={"service": "brunata_connect", "config": {"token": key}},
                    allow_redirects=False,
                ) as response:
                    if response.status != 200:
                        raise ValueError
                    message = await response.json()
                    if message["result"] != "ok":
                        raise ValueError
                    uuid = UUID(message["data"]["uuid"]).hex
            self.db.put(discovery_uuid=uuid)
            self.state = "ready"
        except (
            ClientError,
            TimeoutError,
            ValueError,
            TypeError,
            KeyError,
            AttributeError,
        ):
            # Neither the response nor an exception may disclose a credential.
            self.state = "error"
            log.warning("Home Assistant konnte die Sensoren noch nicht einrichten.")

    async def stop(self):
        if self.job:
            self.job.cancel()
            await asyncio.gather(self.job, return_exceptions=True)
            self.job = None
        self.state = "idle"

    async def withdraw(self, message_id):
        """Remove the old announcement after its local key has been revoked."""
        supervisor_token = os.environ.get("SUPERVISOR_TOKEN")
        if not supervisor_token or not message_id:
            return
        try:
            async with ClientSession(timeout=ClientTimeout(total=5)) as client:
                async with client.delete(
                    f"{URL}/{UUID(message_id).hex}",
                    headers={"Authorization": "Bearer " + supervisor_token},
                    allow_redirects=False,
                ) as response:
                    if response.status not in (200, 204, 404):
                        raise ValueError
        except (ClientError, TimeoutError, ValueError, TypeError, AttributeError):
            log.warning(
                "Der Schlüssel ist ungültig. Die alte Geräteerkennung konnte nicht entfernt werden."
            )
