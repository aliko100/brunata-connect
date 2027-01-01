"""Deliver opt-in local HA notices. Never interpolate app data into shared text."""

import asyncio
import logging
import re

from homeassistant.components import persistent_notification
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import storage

_LOGGER = logging.getLogger(__name__)
_MESSAGES = {
    "readings": "Neue Messwerte sind verfügbar. Öffne BRUNATA Connect für die Monatsübersicht.",
    "errors": "Der Abruf ist gestört. Prüfe den Zugang und den letzten Abruf in BRUNATA Connect.",
}


class Delivery:
    def __init__(self, hass, entry_id):
        self.hass = hass
        self.prefix = f"brunata_connect_{entry_id}_"
        self.store = storage.Store(hass, 1, self.prefix + "notices", atomic_writes=True)
        self.seen = None
        self.pending_save = False
        self._save_lock = asyncio.Lock()

    async def update(self, events):
        # 0.5.1 and earlier omit this optional projection. Malformed input
        # must neither create nor dismiss a legitimate notification.
        if not isinstance(events, dict) or set(events) != set(_MESSAGES):
            return
        if any(value is not None and (
            not isinstance(value, str) or not re.fullmatch("[0-9a-f]{32}", value)
        ) for value in events.values()):
            return

        try:
            if self.seen is None:
                saved = await self.store.async_load()
                self.seen = saved if isinstance(saved, dict) else {}
            for key, message in _MESSAGES.items():
                if self.seen.get(key) == events[key]:
                    continue
                notice_id = self.prefix + key
                if events[key] is None:
                    persistent_notification.async_dismiss(self.hass, notice_id)
                else:
                    persistent_notification.async_create(
                        self.hass, message, title="BRUNATA Connect", notification_id=notice_id
                    )
                self.pending_save = True
            if self.pending_save:
                self.seen = events.copy()
                await self.flush()
        except (OSError, HomeAssistantError):
            # A local storage failure must not make all sensors unavailable.
            _LOGGER.warning("Stand der BRUNATA-Hinweise konnte nicht gespeichert oder gelesen werden.")

    async def flush(self, _event=None):
        """Retry only the outstanding write at reload or shutdown, never the notice."""
        async with self._save_lock:
            if not self.pending_save:
                return
            try:
                await self.store.async_save(self.seen)
                # Core may log a write failure without raising it to the caller.
                self.pending_save = await self.store.async_load() != self.seen
            except (OSError, HomeAssistantError):
                _LOGGER.warning("Stand der BRUNATA-Hinweise konnte nicht gespeichert werden.")

    async def remove(self):
        for key in _MESSAGES:
            persistent_notification.async_dismiss(self.hass, self.prefix + key)
        await self.store.async_remove()
