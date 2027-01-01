"""Supervisor provisioning at the async client boundary, without HA imports."""

import asyncio
import importlib.util
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace as Record
from unittest.mock import patch

PATH = (
    Path(__file__).resolve().parents[2]
    / "custom_components/brunata_connect/provision.py"
)
SOURCE = "https://github.com/aliko100/brunata-connect"
SLUG = "380910bd_brunata_connect"
LOCAL = "local_brunata_connect"


def app(slug=SLUG, state="started", version="0.3.1"):
    return Record(
        slug=slug,
        url=None,
        version=version,
        state=state,
        ingress=True,
        ingress_url="/api/hassio_ingress/example/",
    )


def catalog(source=SOURCE, version="0.3.1"):
    repo = Record(slug="380910bd", source=source, url=SOURCE)
    item = Record(
        slug=SLUG,
        repository="380910bd",
        available=True,
        version_latest=version,
        version=None,
        installed=False,
    )
    return Record(repositories=[repo], addons=[item])


class Supervisor:
    """Track every write and expose state changes to subsequent reads."""

    def __init__(self):
        self.addons = self.store = self
        self.installed = {}
        self.catalog = Record(repositories=[], addons=[])
        self.writes = []
        self.pending = []
        self.startup = []
        self.available = True

    async def list(self):
        return list(self.installed.values())

    async def addon_info(self, slug):
        current = self.installed[slug]
        if current.state == "startup" and self.startup:
            current.state = self.startup.pop(0)
        return current

    async def info(self):
        if self.writes and self.pending:
            self.catalog = self.pending.pop(0)
        return self.catalog

    async def add_repository(self, options):
        self.writes.append(("add", options.repository))

    async def reload(self):
        self.writes.append(("reload",))

    async def addon_availability(self, slug):
        if slug != SLUG or not self.available:
            raise OSError("sensitive diagnostic")

    async def install_addon(self, slug):
        self.writes.append(("install", slug))
        self.installed[slug] = app(slug, "stopped", self.catalog.addons[0].version_latest)

    async def start_addon(self, slug):
        self.writes.append(("start", slug))
        self.installed[slug].state = "startup" if self.startup else "started"


class ProvisionTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        spec = importlib.util.spec_from_file_location("provision", PATH)
        self.module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.module)
        self.enterContext(
            patch.dict(
                sys.modules,
                {
                    "aiohasupervisor": Record(SupervisorError=OSError),
                    "aiohasupervisor.models.addons": Record(StoreAddRepository=Record),
                },
            )
        )
        self.module.POLL_INTERVAL = 0
        self.client = Supervisor()

    async def failure(self, reason):
        with self.assertRaises(self.module.ProvisionError) as caught:
            await self.module.prepare(self.client)
        self.assertEqual(caught.exception.reason, reason)
        self.assertNotIn("sensitive diagnostic", str(caught.exception))

    async def test_fresh_install_waits_for_catalog_then_starts_once(self):
        self.client.pending = [self.client.catalog, catalog()]
        self.client.startup = ["startup", "started"]
        for _ in range(2):
            self.assertEqual(await self.module.prepare(self.client), SLUG)
        self.assertEqual(
            self.client.writes, [("add", SOURCE), ("install", SLUG), ("start", SLUG)]
        )

    async def test_matching_release_candidate_can_be_installed_and_reused(self):
        version = "1.0.0-RC1"
        self.client.pending = [catalog(version=version)]
        for _ in range(2):
            slug = await self.module.prepare(self.client, integration_version=version)
            self.assertEqual(slug, SLUG)
        self.assertEqual(self.client.installed[SLUG].version, version)
        self.assertEqual(
            self.client.writes, [("add", SOURCE), ("install", SLUG), ("start", SLUG)]
        )

    async def test_unmatched_and_malformed_previews_cannot_install_or_start(self):
        candidate = "1.0.0-RC1"
        for version, installed in (
            ("1.0.0-RC2", candidate), (candidate, "1.0.0"), (candidate, None),
            ("1.0.0-beta", "1.0.0-beta"), ("1.0.0-RC0", "1.0.0-RC0"),
            ("1.0.0-RC1-dev", candidate), ("1.0.0-rc1", candidate),
        ):
            for existing in (True, False):
                with self.subTest(version=version, integration=installed, existing=existing):
                    client = Supervisor()
                    if existing:
                        client.installed[LOCAL] = app(LOCAL, "stopped", version)
                    else:
                        client.catalog = catalog(version=version)
                    with self.assertRaises(self.module.ProvisionError) as caught:
                        await self.module.prepare(client, integration_version=installed)
                    self.assertEqual(caught.exception.reason, "update_required")
                    self.assertEqual(client.writes, [] if existing else [("reload",)])

    async def test_stable_app_remains_compatible_with_candidate_integration(self):
        self.client.installed[LOCAL] = app(LOCAL, version="0.9.0")
        selected = await self.module.prepare(self.client, integration_version="1.0.0-RC1")
        self.assertEqual(selected, LOCAL)
        self.assertFalse(self.client.writes)

    async def test_catalog_changes_during_availability_stop_install(self):
        candidate = "1.0.0-RC1"
        for change, reason in (
            ("version", "update_required"), ("source", "repository_failed"),
            ("unavailable", "install_failed"), ("installed", "install_failed"),
        ):
            with self.subTest(change=change):
                client = Supervisor()
                client.catalog = catalog(version=candidate)

                async def changed(slug, client=client, change=change):
                    self.assertEqual(slug, SLUG)
                    if change == "version":
                        client.catalog = catalog(version="1.0.0-RC2")
                    elif change == "source":
                        client.catalog = catalog(source=SOURCE + "-fork", version=candidate)
                    elif change == "unavailable":
                        client.catalog.addons[0].available = False
                    else:
                        client.catalog.addons[0].installed = True

                client.addon_availability = changed
                with self.assertRaises(self.module.ProvisionError) as caught:
                    await self.module.prepare(client, integration_version=candidate)
                self.assertEqual(caught.exception.reason, reason)
                self.assertFalse(client.writes)

    async def test_supervisor_replacing_release_inside_install_cannot_trigger_start(self):
        candidate = "1.0.0-RC1"
        self.client.catalog = catalog(version=candidate)
        install = self.client.install_addon

        async def changed(slug):
            self.client.catalog = catalog(version="1.0.0-RC2")
            await install(slug)

        self.client.install_addon = changed
        with self.assertRaises(self.module.ProvisionError) as caught:
            await self.module.prepare(self.client, integration_version=candidate)
        self.assertEqual(caught.exception.reason, "update_required")
        self.assertEqual(self.client.writes, [("install", SLUG)])

    async def test_running_local_app_never_touches_store_or_restarts(self):
        self.client.installed[LOCAL] = app(LOCAL, version="0.10.0")
        self.assertEqual(await self.module.prepare(self.client), LOCAL)
        self.assertEqual(self.client.writes, [])

    async def test_stopped_local_app_is_started_in_place(self):
        self.client.installed[LOCAL] = app(LOCAL, "stopped")
        self.assertEqual(await self.module.prepare(self.client), LOCAL)
        self.assertEqual(self.client.writes, [("start", LOCAL)])

    async def test_startup_is_not_started_again(self):
        self.client.installed[SLUG] = app(state="startup")
        self.client.startup = ["startup", "started"]
        self.assertEqual(await self.module.prepare(self.client), SLUG)
        self.assertEqual(self.client.writes, [])

    async def test_multiple_apps_abort_before_any_write(self):
        self.client.installed = {slug: app(slug, "stopped") for slug in (LOCAL, SLUG)}
        await self.failure("multiple_apps")
        self.assertEqual(self.client.writes, [])

    async def test_incompatible_installed_versions_are_left_untouched(self):
        for version in ("0.3.0", "0.3.1-beta", None):
            self.client.installed[LOCAL] = app(LOCAL, "stopped", version)
            await self.failure("update_required")
        self.assertEqual(self.client.writes, [])

    async def test_existing_repository_and_unrelated_app_are_preserved(self):
        self.client.catalog = catalog()
        other = "other_brunata_connect"
        self.client.installed[other] = app(other)
        self.assertEqual(await self.module.prepare(self.client), SLUG)
        self.assertEqual(self.client.writes, [("install", SLUG), ("start", SLUG)])

    async def test_repository_identity_is_checked_after_addition(self):
        self.client.pending = [catalog(source=SOURCE + "-fork")]
        await self.failure("repository_failed")
        self.assertEqual(self.client.writes, [("add", SOURCE)])

    async def test_lookalike_source_and_wrong_store_identity_are_rejected(self):
        self.client.catalog = catalog(source=SOURCE + "#branch")
        await self.failure("repository_failed")
        self.client.catalog = catalog()
        self.client.catalog.addons[0].repository = "other"
        await self.failure("repository_failed")
        self.assertEqual(self.client.writes, [])

    async def test_stale_catalog_is_refreshed_once_before_install(self):
        self.client.catalog = catalog(version="0.3.0")
        self.client.pending = [catalog()]
        self.assertEqual(await self.module.prepare(self.client), SLUG)
        self.assertEqual(
            self.client.writes, [("reload",), ("install", SLUG), ("start", SLUG)]
        )

    async def test_stale_catalog_cannot_install_incompatible_release(self):
        self.client.catalog = catalog(version="0.3.0")
        await self.failure("update_required")
        self.assertEqual(self.client.writes, [("reload",)])

    async def test_availability_failure_blocks_installation(self):
        self.client.catalog = catalog()
        self.client.available = False
        await self.failure("install_failed")
        self.assertEqual(self.client.writes, [])

    async def test_build_timeout_does_not_attempt_start(self):
        self.module.BUILD_TIMEOUT = 0
        self.client.catalog = catalog()
        self.client.install_addon = lambda slug: asyncio.Event().wait()
        await self.failure("install_failed")
        self.assertEqual(self.client.writes, [])

    async def test_missing_catalog_and_missing_ingress_are_bounded(self):
        await self.failure("repository_failed")
        current = self.client.installed[SLUG] = app()
        current.ingress_url = "https://example.invalid/"
        await self.failure("start_failed")
        current.ingress_url = "/api/hassio_ingress/example/"
        current.ingress = False
        await self.failure("start_failed")
        self.assertEqual(self.client.writes, [("add", SOURCE)])

    async def test_slow_repository_clone_is_not_submitted_twice(self):
        async def slow_add(options):
            self.client.writes.append(("add", options.repository))
            raise TimeoutError

        self.client.add_repository = slow_add
        self.client.pending = [self.client.catalog, catalog()]
        self.assertEqual(await self.module.prepare(self.client), SLUG)
        self.assertEqual(
            self.client.writes, [("add", SOURCE), ("install", SLUG), ("start", SLUG)]
        )

    async def test_alternate_repository_slug_does_not_trigger_second_install(self):
        for suffix in (".git", "/", "#branch", ".git/"):
            self.client.catalog = catalog(source=SOURCE + suffix)
            self.client.catalog.repositories[0].slug = "other"
            self.client.catalog.addons[0].slug = "other_brunata_connect"
            await self.failure("repository_failed")
            self.assertEqual(self.client.writes, [])

    async def test_unrecognized_installed_slug_cannot_claim_project_url(self):
        other = "other_brunata_connect"
        self.client.installed[other] = app(other)
        self.client.installed[other].url = SOURCE
        await self.failure("repository_failed")
        self.assertEqual(self.client.writes, [])

    async def test_read_failure_is_translated(self):
        async def fail():
            raise OSError("sensitive diagnostic")

        self.client.list = fail
        await self.failure("cannot_connect")
        self.assertEqual(self.client.writes, [])

    async def test_unknown_state_after_install_can_be_started(self):
        self.client.installed[SLUG] = app(state="unknown")
        self.assertEqual(await self.module.prepare(self.client), SLUG)
        self.assertEqual(self.client.writes, [("start", SLUG)])

    async def test_local_install_during_repository_clone_wins(self):
        async def add(options):
            self.client.writes.append(("add", options.repository))
            self.client.installed[LOCAL] = app(LOCAL)
            self.client.catalog = catalog()

        self.client.add_repository = add
        self.assertEqual(await self.module.prepare(self.client), LOCAL)
        self.assertEqual(self.client.writes, [("add", SOURCE)])

    async def test_parallel_install_during_build_does_not_start_ambiguous_app(self):
        async def install(slug):
            self.client.writes.append(("install", slug))
            self.client.installed = {key: app(key, "stopped") for key in (slug, LOCAL)}

        self.client.install_addon = install
        self.client.catalog = catalog()
        await self.failure("multiple_apps")
        self.assertEqual(self.client.writes, [("install", SLUG)])
