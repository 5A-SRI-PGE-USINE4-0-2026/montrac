"""Vrais serveurs PyModbus en thread, bornes et nettoyage systématiques."""
import asyncio
import threading

import pytest

from montrac_modbus.client import MontracClient
from montrac_modbus.model import ModelConfig
from montrac_modbus.server import MockServer


class ServerThread:
    def __init__(self, server):
        self.server = server
        self.loop = asyncio.new_event_loop()
        self.thread = threading.Thread(target=self._run, name="montrac-test-plc", daemon=True)
        self.closed = False
        self.thread.start()
        try:
            self.call(server.start())
        except BaseException:
            self.close()
            raise

    def _run(self):
        asyncio.set_event_loop(self.loop)
        # Garde le nettoyage borné même si le sandbox refuse le réveil socketpair.
        def pulse():
            self.loop.call_later(.02, pulse)
        pulse()
        try:
            self.loop.run_forever()
        finally:
            remaining = asyncio.all_tasks(self.loop)
            for task in remaining:
                task.cancel()
            if remaining:
                self.loop.run_until_complete(asyncio.gather(*remaining, return_exceptions=True))
            self.loop.run_until_complete(self.loop.shutdown_asyncgens())
            self.loop.close()

    def call(self, coroutine):
        return asyncio.run_coroutine_threadsafe(coroutine, self.loop).result(timeout=4)

    def close(self):
        if self.closed:
            return
        self.closed = True
        try:
            self.call(self.server.stop())
        finally:
            self.loop.call_soon_threadsafe(self.loop.stop)
            self.thread.join(timeout=4)
            assert not self.thread.is_alive(), "Thread serveur non arrêté"


@pytest.fixture
def server_factory(tmp_path):
    servers = []
    def make(**kwargs):
        defaults = dict(port=0, state_path=tmp_path / f"plc-{len(servers)}.sqlite3", initialize=True,
                        config=ModelConfig(movement_s=.08, fault_timeout_s=.1), tick_s=.005)
        defaults.update(kwargs)
        thread = ServerThread(MockServer(**defaults))
        servers.append(thread)
        return thread
    yield make
    for server in reversed(servers):
        server.close()


@pytest.fixture
def server(server_factory):
    return server_factory()


@pytest.fixture
def client_factory(tmp_path):
    clients = []
    def make(server, **kwargs):
        defaults = dict(port=server.server.port, journal_path=tmp_path / f"client-{len(clients)}.sqlite3",
                        initialize=True, timeout=.08, poll_s=.005, stale_s=.15, sync_timeout=.3)
        defaults.update(kwargs)
        client = MontracClient(**defaults)
        clients.append(client)
        client.connect()
        client.synchronize(timeout=.3)
        return client
    yield make
    for client in reversed(clients):
        client.close()


@pytest.fixture
def client(server, client_factory):
    return client_factory(server)
