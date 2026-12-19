"""Supervisor interactions are simulated. No live installations or device requests."""
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace as Record
from unittest.mock import AsyncMock, patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"custom_components"/"st_companion"))
import installer as setup


class Installation(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.repo = Record(slug="abcd1234", source=setup.REPOSITORY)
        self.app = Record(slug="abcd1234_st_companion", repository="abcd1234",
                          state="started", hostname="abcd1234-st-companion",
                          stdin=True, available=True)
        self.store = Record(repositories_list=AsyncMock(return_value=[self.repo]),
                            addons_list=AsyncMock(return_value=[self.app]),
                            add_repository=AsyncMock(), install_addon=AsyncMock())
        self.apps = Record(list=AsyncMock(return_value=[self.app]),
                           start_addon=AsyncMock(), addon_info=AsyncMock(return_value=self.app),
                           write_addon_stdin=AsyncMock())
        self.client = Record(store=self.store, addons=self.apps)
        self.enterContext(patch("installer.asyncio.sleep", new=AsyncMock()))

    async def prepare(self):
        return await setup.prepare(self.client, Record)

    async def test_empty_install_and_delayed_store(self):
        self.store.repositories_list.side_effect = [[], [], [self.repo]]
        self.apps.list.side_effect = [[], [], [Record(**{**vars(self.app), "state":"stopped"})]]
        self.assertIs(await self.prepare(),self.app)
        self.store.add_repository.assert_awaited_once_with(Record(repository=setup.REPOSITORY))
        self.store.install_addon.assert_awaited_once_with(self.app.slug)
        self.apps.start_addon.assert_awaited_once_with(self.app.slug)

    async def test_app_first(self):
        self.assertIs(await self.prepare(),self.app)
        self.store.add_repository.assert_not_awaited()
        self.store.install_addon.assert_not_awaited()
        self.apps.start_addon.assert_not_awaited()

    async def test_existing_repository_and_concurrent_install(self):
        self.apps.list.side_effect = [[], [self.app]]
        self.assertIs(await self.prepare(),self.app)
        self.store.add_repository.assert_not_awaited()
        self.store.install_addon.assert_not_awaited()

    async def test_stopped(self):
        self.apps.list.return_value = [Record(**{**vars(self.app), "state":"stopped"})]
        await self.prepare()
        self.apps.start_addon.assert_awaited_once()
        self.store.install_addon.assert_not_awaited()

    async def test_wrong_repository_or_hostname(self):
        self.repo.source = setup.REPOSITORY + "-fork"
        self.repo.url = setup.REPOSITORY
        with self.assertRaisesRegex(setup.SetupProblem,"conflict"):
            await self.prepare()
        self.repo.source = setup.REPOSITORY
        self.app.hostname = "bad.host"
        with self.assertRaisesRegex(setup.SetupProblem,"conflict"):
            await self.prepare()
        self.apps.write_addon_stdin.assert_not_awaited()

    async def test_ambiguous(self):
        self.apps.list.return_value.append(Record(slug="local_st_companion"))
        with self.assertRaisesRegex(setup.SetupProblem,"conflict"):
            await self.prepare()
        self.store.install_addon.assert_not_awaited()

    async def test_missing_from_store(self):
        self.apps.list.return_value = []
        self.store.addons_list.return_value = []
        with self.assertRaisesRegex(setup.SetupProblem,"store"):
            await self.prepare()
        self.store.install_addon.assert_not_awaited()

    async def test_start_failure(self):
        self.app.state = "error"
        with self.assertRaisesRegex(setup.SetupProblem,"unavailable"):
            await self.prepare()

    async def test_manual_legacy(self):
        self.app.stdin = False
        with self.assertRaisesRegex(setup.SetupProblem,"legacy"):
            await setup.connect(self.client, self.app, AsyncMock())
        self.apps.write_addon_stdin.assert_not_awaited()

    async def test_one_ticket_retry(self):
        exchange = AsyncMock(side_effect=[ConnectionError, ValueError, None])
        await setup.connect(self.client, self.app, exchange)
        self.apps.write_addon_stdin.assert_awaited_once()
        slug, ticket = self.apps.write_addon_stdin.await_args.args
        self.assertEqual(slug,self.app.slug)
        self.assertTrue(ticket.startswith(b"STC1:"))
        exchange.assert_awaited_with(self.app.hostname+"."+ticket[5:].decode(),automatic=True)

    async def test_no_response(self):
        with self.assertRaisesRegex(setup.SetupProblem,"unavailable"):
            await setup.connect(self.client,self.app,AsyncMock(side_effect=ConnectionError))
