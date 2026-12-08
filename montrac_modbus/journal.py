"""Persistance minimale et verrou de processus ; aucune commande rejouée."""
import fcntl
import json
from pathlib import Path
import sqlite3

from .protocol import Command


class JournalError(RuntimeError):
    pass


class StateFile:
    def __init__(self, path, *, initialize=False):
        self.path = Path(path)
        self.connection = None
        self.lock = None
        new_file = not self.path.exists()
        self.new_file = new_file
        if new_file and not initialize:
            raise JournalError("État absent : initialisation explicite requise")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        try:
            self.lock = open(str(self.path) + ".lock", "a+b")
            fcntl.flock(self.lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.connection = sqlite3.connect(self.path)
            self.connection.execute("PRAGMA synchronous=FULL")
            self.connection.execute("PRAGMA journal_mode=DELETE")
            if self.connection.execute("PRAGMA integrity_check").fetchone() != ("ok",):
                raise JournalError("État corrompu")
            if new_file:
                with self.connection:
                    self.connection.execute("CREATE TABLE metadata (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
                    self.connection.execute("INSERT INTO metadata VALUES ('kind', ?)", (type(self).__name__,))
                    self.connection.execute("PRAGMA user_version=1")
            row = self.connection.execute("SELECT value FROM metadata WHERE key='kind'").fetchone()
            if row != (type(self).__name__,) or self.connection.execute("PRAGMA user_version").fetchone() != (1,):
                raise JournalError("Format ou propriétaire du fichier d'état invalide")
        except (OSError, sqlite3.Error, JournalError) as exc:
            self.close()
            raise JournalError(f"État indisponible ou déjà utilisé : {exc}") from exc

    def close(self):
        if self.connection is not None:
            self.connection.close()
            self.connection = None
        if self.lock is not None:
            self.lock.close()
            self.lock = None

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()


class BootCounter(StateFile):
    def next_boot(self):
        with self.connection:
            row = self.connection.execute("SELECT value FROM metadata WHERE key='boot'").fetchone()
            if row is None and not self.new_file:
                raise JournalError("Compteur d'époque manquant ; aucune réinitialisation")
            boot = int(row[0]) + 1 if row else 1
            if boot > 0xFFFFFFFF:
                raise JournalError("Époque épuisée ; aucune remise à zéro")
            self.connection.execute("INSERT OR REPLACE INTO metadata VALUES ('boot', ?)", (str(boot),))
        self.new_file = False
        return boot


class CommandJournal(StateFile):
    TERMINAL = ("DONE", "FAILED", "REJECTED", "NOT_SENT")

    def __init__(self, path, endpoint, *, initialize=False):
        super().__init__(path, initialize=initialize)
        try:
            with self.connection:
                row = self.connection.execute("SELECT value FROM metadata WHERE key='endpoint'").fetchone()
                if row and row[0] != endpoint:
                    raise JournalError("Le journal appartient à une autre destination")
                self.connection.execute("INSERT OR IGNORE INTO metadata VALUES ('endpoint', ?)", (endpoint,))
                if self.new_file:
                    self.connection.execute('''CREATE TABLE commands (
                    request_id TEXT PRIMARY KEY, boot INTEGER NOT NULL, id INTEGER NOT NULL,
                    payload TEXT NOT NULL, stage TEXT NOT NULL, detail TEXT NOT NULL,
                    UNIQUE(boot,id))''')
                else:
                    self.connection.execute("SELECT request_id,boot,id,payload,stage,detail FROM commands LIMIT 1")
        except Exception:
            self.close()
            raise

    def lookup(self, request_id):
        row = self.connection.execute(
            "SELECT request_id,boot,id,payload,stage,detail FROM commands WHERE request_id=?", (request_id,)
        ).fetchone()
        return self._record(row) if row else None

    @staticmethod
    def _record(row):
        request_id, boot, identity, payload, stage, detail = row
        return {"request_id": request_id, "command": Command(boot, identity, *json.loads(payload)),
                "stage": stage, "detail": detail}

    def pending(self):
        placeholders = ",".join("?" for _ in self.TERMINAL)
        rows = self.connection.execute(
            f"SELECT request_id,boot,id,payload,stage,detail FROM commands WHERE stage NOT IN ({placeholders})",
            self.TERMINAL,
        ).fetchall()
        if len(rows) > 1:
            raise JournalError("Plusieurs commandes non résolues dans le journal")
        return self._record(rows[0]) if rows else None

    def allocate(self, request_id, boot, plc_ack_id, payload):
        if self.pending():
            raise JournalError("Commande non résolue")
        with self.connection:
            row = self.connection.execute("SELECT MAX(id) FROM commands WHERE boot=?", (boot,)).fetchone()
            identity = max(row[0] or 0, plc_ack_id) + 1
            if identity > 0xFFFFFFFF:
                raise JournalError("Identifiants épuisés ; aucune remise à zéro")
            command = Command(boot, identity, *payload)
            self.connection.execute("INSERT INTO commands VALUES (?,?,?,?,?,?)",
                                    (request_id, boot, identity, json.dumps(payload), "PREPARED", ""))
        return command

    def update(self, request_id, stage, detail=""):
        with self.connection:
            result = self.connection.execute("UPDATE commands SET stage=?,detail=? WHERE request_id=?",
                                             (stage, detail, request_id))
            if result.rowcount != 1:
                raise JournalError("Identité absente du journal")
