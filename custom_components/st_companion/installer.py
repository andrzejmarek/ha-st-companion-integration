"""Install only the published app. Do not remove, upgrade or replace installations."""
import asyncio
import re

from cryptography.fernet import Fernet

REPOSITORY = "https://github.com/andrzejmarek/ha-st-companion-addon"
SUFFIX = "_st_companion"


class SetupProblem(Exception):
    """Public, translated failure category. Never include a ticket or a response."""


def trusted(repos):
    return {r.slug for r in repos
            if re.fullmatch("[0-9a-f]{8}", r.slug)
            and r.source.rstrip("/").removesuffix(".git").lower() == REPOSITORY.lower()}


def installed(apps):
    matches = [a for a in apps if a.slug.endswith(SUFFIX)]
    if len(matches) > 1:
        raise SetupProblem("conflict")
    return matches[0] if matches else None


async def prepare(client, repository_request):
    """Re-check the installed app and its source on every attempt."""
    app = installed(await client.addons.list())
    repos = trusted(await client.store.repositories_list())
    if app is None:
        if not repos:
            await client.store.add_repository(repository_request(repository=REPOSITORY))
        for attempt in range(16):
            if not repos:
                repos = trusted(await client.store.repositories_list())
            matches = [a for a in await client.store.addons_list()
                       if a.repository in repos and a.slug == a.repository + SUFFIX]
            if matches:
                break
            if attempt < 15:
                await asyncio.sleep(2)
        if len(matches) != 1 or not matches[0].available:
            raise SetupProblem("store")
        app = installed(await client.addons.list())
        if app is None:
            await client.store.install_addon(matches[0].slug)
            app = installed(await client.addons.list())
            if app is None:
                raise SetupProblem("store")
    if app.repository not in repos or app.slug != app.repository + SUFFIX:
        raise SetupProblem("conflict")
    if app.state == "stopped":
        await client.addons.start_addon(app.slug)
    for _ in range(45):
        info = await client.addons.addon_info(app.slug)
        if info.state == "started":
            if info.hostname != app.slug.replace("_", "-") or info.repository != app.repository:
                raise SetupProblem("conflict")
            return info
        if info.state == "error":
            break
        await asyncio.sleep(2)
    raise SetupProblem("unavailable")


async def connect(client, info, exchange):
    """Send an ephemeral ticket via Supervisor. Only ciphertext travels over RPC."""
    if not info.stdin:
        raise SetupProblem("legacy")
    ticket = Fernet.generate_key()
    await client.addons.write_addon_stdin(info.slug, b"STC1:" + ticket)
    async with asyncio.timeout(25):
        for delay in (0.25, 0.5, 1, 2, 3, 4, 5):
            await asyncio.sleep(delay)
            try:
                await exchange(info.hostname + "." + ticket.decode("ascii"), automatic=True)
                return
            except (ValueError, TimeoutError, ConnectionError):
                continue
    raise SetupProblem("unavailable")
