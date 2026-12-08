import sqlite3

import pytest

from montrac_modbus.journal import BootCounter, CommandJournal, JournalError


def test_boot_epoch_persists_and_increases(tmp_path):
    path = tmp_path / "boot.db"
    with BootCounter(path, initialize=True) as store:
        assert store.next_boot() == 1
    with BootCounter(path) as store:
        assert store.next_boot() == 2


def test_missing_state_requires_explicit_initialization(tmp_path):
    with pytest.raises(JournalError):
        BootCounter(tmp_path / "absent.db")


@pytest.mark.parametrize("data", [b"", b"not a sqlite database"])
def test_damaged_state_cannot_be_reset_by_initialize(tmp_path, data):
    path = tmp_path / "bad.db"
    path.write_bytes(data)
    with pytest.raises(JournalError):
        BootCounter(path, initialize=True)


def test_journal_retains_pending_and_allocation(tmp_path):
    path = tmp_path / "journal.db"
    with CommandJournal(path, "local", initialize=True) as journal:
        command = journal.allocate("uuid-1", 1, 10, (1, 1, 1))
        assert command.command_id == 11
        journal.update("uuid-1", "COMMIT_POSSIBLE")
    with CommandJournal(path, "local") as journal:
        assert journal.pending()["command"] == command
        assert journal.pending()["stage"] == "COMMIT_POSSIBLE"
        with pytest.raises(JournalError):
            journal.allocate("uuid-2", 1, 0, (1, 1, 2))
        journal.update("uuid-1", "DONE")
        assert journal.allocate("uuid-2", 1, 0, (1, 1, 2)).command_id == 12


def test_journal_exclusive_and_bound_to_endpoint(tmp_path):
    path = tmp_path / "journal.db"
    with CommandJournal(path, "local", initialize=True):
        with pytest.raises(JournalError):
            CommandJournal(path, "local")
    with pytest.raises(JournalError):
        CommandJournal(path, "another")


def test_epoch_overflow_inhibits(tmp_path):
    with BootCounter(tmp_path / "boot.db", initialize=True) as store:
        store.next_boot()
        with store.connection:
            store.connection.execute("UPDATE metadata SET value='4294967295' WHERE key='boot'")
        with pytest.raises(JournalError):
            store.next_boot()


def test_command_id_overflow_inhibits(tmp_path):
    with CommandJournal(tmp_path / "journal.db", "local", initialize=True) as journal:
        with pytest.raises(JournalError):
            journal.allocate("uuid-1", 1, 0xFFFFFFFF, (1, 1, 1))
        assert journal.pending() is None
