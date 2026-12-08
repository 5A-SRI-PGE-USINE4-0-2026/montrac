"""Régressions sans réseau : une lecture tardive ne rouvre pas un délai expiré."""
from dataclasses import replace
from uuid import uuid4

import pytest

from montrac_modbus.client import MontracClient
from montrac_modbus.journal import CommandJournal
from montrac_modbus.model import MockPLC
from montrac_modbus.protocol import Acceptance, Execution, Position, Snapshot, UncertainCommand
from montrac_modbus.register_map import R, STATUS_WORDS


@pytest.mark.parametrize('wait_method,execution', [('wait_ack', Execution.ACCEPTED), ('wait_result', Execution.DONE)])
def test_response_after_deadline_stays_pending(tmp_path, monkeypatch, wait_method, execution):
    path = tmp_path / 'client.sqlite3'
    request_id = str(uuid4())
    with CommandJournal(path, '127.0.0.1:15020/1', initialize=True) as journal:
        command = journal.allocate(request_id, 1, 0, (1, 1, 1))
        journal.update(request_id, 'COMMIT_POSSIBLE')
    snapshot = replace(Snapshot.decode(MockPLC(1).read(R.SNAPSHOT, STATUS_WORDS)),
                       ack_id=command.command_id, ack_payload=command.payload,
                       acceptance=Acceptance.ACCEPTED, execution=execution,
                       positions=(Position.LEFT, Position.UNAVAILABLE, Position.UNAVAILABLE, Position.UNAVAILABLE))
    now = [100.0]
    monkeypatch.setattr('montrac_modbus.client.time.monotonic', lambda: now[0])
    class LateClient(MontracClient):
        @property
        def stale(self):
            return False

        def read_snapshot(self, timeout=1.0):
            now[0] += .060  # La lecture franchit le délai applicatif de 10 ms.
            return snapshot
    client = LateClient(journal_path=path)
    try:
        with pytest.raises(UncertainCommand):
            getattr(client, wait_method)(command, timeout=.010)
        assert client.pending['stage'] == 'INDETERMINATE'
        assert client.write_attempts == []
        # Une lecture ultérieure peut confirmer l'état conservé, sans renvoi.
        observed = client.reconcile(timeout=.5)
        assert observed.execution == execution
        if execution.terminal:
            assert client.pending is None
            assert client.journal.lookup(request_id)['stage'] == 'DONE'
        else:
            assert client.pending['stage'] == 'ACCEPTED'
        assert client.write_attempts == []
    finally:
        client.close()
