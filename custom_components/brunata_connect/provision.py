"""Prepare the approved Supervisor app after explicit user consent."""

import asyncio
import re

SOURCE = "https://github.com/aliko100/brunata-connect"
REPOSITORY = "380910bd"
SLUG = "380910bd_brunata_connect"
LOCAL = "local_brunata_connect"
BUILD_TIMEOUT = 900
POLL_INTERVAL = 2
POLL_ATTEMPTS = 15


class ProvisionError(Exception):
    """Expose only a translated reason to the flow."""

    def __init__(self, reason):
        super().__init__(reason)
        self.reason = reason


def _compatible(version, integration_version):
    """Allow supported stable releases and only the loaded integration's own RC."""
    if not isinstance(version, str):
        return False
    if re.fullmatch(r"[1-9][0-9]*\.[0-9]+\.[0-9]+-RC[1-9][0-9]*", version):
        return version == integration_version
    return bool(
        re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version)
        and tuple(map(int, version.split("."))) >= (0, 3, 1)
    )


def _project_url(url):
    """Recognize alternate spellings only to prevent duplicate installations."""
    source = (url or "").partition("#")[0].partition("?")[0].lower()
    return source.rstrip("/").removesuffix(".git") == SOURCE


def _catalog_entry(info):
    # Repository.url is publisher metadata. Only source identifies the clone.
    repositories = [
        repo
        for repo in info.repositories
        if repo.slug == REPOSITORY or _project_url(repo.source)
    ]
    apps = [app for app in info.addons if app.slug == SLUG]
    if not repositories and not apps:
        return False, None
    if (
        len(repositories) != 1
        or repositories[0].slug != REPOSITORY
        or repositories[0].source != SOURCE
        or len(apps) > 1
        or (apps and apps[0].repository != REPOSITORY)
    ):
        raise ProvisionError("repository_failed")
    return True, apps[0] if apps else None


async def _store_app(store, integration_version):
    present, app = _catalog_entry(await store.info())
    if app and _compatible(app.version_latest, integration_version):
        return app
    if present:
        # Supervisor has no per-repository refresh. Only refresh a stale catalog.
        await store.reload()
    else:
        from aiohasupervisor.models.addons import StoreAddRepository

        try:
            await store.add_repository(StoreAddRepository(repository=SOURCE))
        except TimeoutError:
            # Supervisor shields the clone beyond the client's 10-second timeout.
            # Only poll the result, never submit the same write again.
            pass

    for attempt in range(POLL_ATTEMPTS):
        if attempt:
            await asyncio.sleep(POLL_INTERVAL)
        _, app = _catalog_entry(await store.info())
        if app:
            if not _compatible(app.version_latest, integration_version):
                raise ProvisionError("update_required")
            return app
    raise ProvisionError("repository_failed")


async def _start(addons, slug, integration_version):
    for attempt in range(POLL_ATTEMPTS):
        if attempt:
            await asyncio.sleep(POLL_INTERVAL)
        app = await addons.addon_info(slug)
        if app.slug != slug or not app.ingress:
            raise ProvisionError("start_failed")
        if not _compatible(app.version, integration_version):
            raise ProvisionError("update_required")
        if app.state == "started" and (app.ingress_url or "").startswith(
            "/api/hassio_ingress/"
        ):
            return slug
        if not attempt and app.state in ("stopped", "error", "unknown"):
            await addons.start_addon(slug)
    raise ProvisionError("start_failed")


async def _installed(addons):
    apps = await addons.list()
    installed = [app.slug for app in apps if app.slug in (SLUG, LOCAL)]
    if len(installed) > 1:
        raise ProvisionError("multiple_apps")
    if installed:
        return installed[0]
    if any(_project_url(app.url) for app in apps):
        raise ProvisionError("repository_failed")
    return None


async def prepare(client, *, integration_version=None) -> str:
    """Reuse one installed app or install the pinned app and wait for Ingress."""
    from aiohasupervisor import SupervisorError

    reason = "cannot_connect"
    try:
        slug = await _installed(client.addons)
        if not slug:
            reason = "repository_failed"
            async with asyncio.timeout(360):
                app = await _store_app(client.store, integration_version)
            # A user may have installed a local copy during the clone or build.
            reason = "install_failed"
            slug = await _installed(client.addons)
            if not slug:
                if app.installed or not app.available:
                    raise ProvisionError(reason)
                await client.store.addon_availability(SLUG)
                # Supervisor installs by slug. Its catalog can change while we
                # wait for availability, so check the current entry again.
                _, latest = _catalog_entry(await client.store.info())
                if not latest or latest.installed or not latest.available:
                    raise ProvisionError(reason)
                if not _compatible(latest.version_latest, integration_version):
                    raise ProvisionError("update_required")
                # aiohasupervisor disables its HTTP timeout during foreground builds.
                async with asyncio.timeout(BUILD_TIMEOUT):
                    await client.store.install_addon(SLUG)
                slug = await _installed(client.addons)
                if not slug:
                    raise ProvisionError(reason)
        reason = "start_failed"
        async with asyncio.timeout(100):
            return await _start(client.addons, slug, integration_version)
    except (SupervisorError, TimeoutError):
        raise ProvisionError(reason) from None
