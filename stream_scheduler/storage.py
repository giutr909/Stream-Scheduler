"""Persistência local (SQLite) dos agendamentos e do log de eventos."""

import sqlite3
import threading
from datetime import timedelta
from pathlib import Path

from .i18n import tr
from .timeutil import to_iso, utcnow

ACTIVE_STATES = ("pending", "starting", "live")

# Dados vindos da API do YouTube (títulos, mensagens) não ficam guardados indefinidamente:
# agendamentos encerrados e eventos do log são apagados depois deste prazo.
RETENTION_DAYS = 30

SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    broadcast_id  TEXT    NOT NULL,
    title         TEXT,
    start_at      TEXT    NOT NULL,
    end_at        TEXT,
    auto_stop     INTEGER NOT NULL DEFAULT 0,
    wait_minutes  INTEGER NOT NULL DEFAULT 15,
    state         TEXT    NOT NULL DEFAULT 'pending',
    message       TEXT,
    created_at    TEXT    NOT NULL,
    updated_at    TEXT    NOT NULL
);
CREATE INDEX IF NOT EXISTS jobs_state ON jobs(state);
CREATE TABLE IF NOT EXISTS events (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    ts       TEXT    NOT NULL,
    job_id   INTEGER,
    level    TEXT    NOT NULL,
    message  TEXT    NOT NULL
);
"""

JOB_FIELDS = {"title", "start_at", "end_at", "auto_stop", "wait_minutes", "state", "message"}


def _job(row) -> dict | None:
    if row is None:
        return None
    d = dict(row)
    d["auto_stop"] = bool(d["auto_stop"])
    return d


class Store:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._lock = threading.Lock()
        with self._lock:
            self._conn.executescript(SCHEMA)
            self._conn.commit()

    def _write(self, sql: str, params=()) -> int:
        with self._lock:
            cur = self._conn.execute(sql, params)
            self._conn.commit()
            return cur.lastrowid

    def _update(self, sql: str, params=()) -> int:
        with self._lock:
            cur = self._conn.execute(sql, params)
            self._conn.commit()
            return cur.rowcount

    def _all(self, sql: str, params=()) -> list:
        with self._lock:
            return self._conn.execute(sql, params).fetchall()

    # ---------------------------------------------------------------- jobs
    def add_job(self, broadcast_id, title, start_at, end_at=None, auto_stop=False, wait_minutes=15) -> dict:
        now = to_iso(utcnow())
        job_id = self._write(
            "INSERT INTO jobs (broadcast_id, title, start_at, end_at, auto_stop, wait_minutes, state,"
            " message, created_at, updated_at) VALUES (?,?,?,?,?,?,'pending',?,?,?)",
            (broadcast_id, title, to_iso(start_at), to_iso(end_at) if end_at else None,
             int(auto_stop), wait_minutes, tr("Aguardando horário"), now, now),
        )
        return self.get_job(job_id)

    def get_job(self, job_id: int) -> dict | None:
        rows = self._all("SELECT * FROM jobs WHERE id = ?", (job_id,))
        return _job(rows[0]) if rows else None

    def list_jobs(self, limit: int = 200) -> list[dict]:
        return [_job(r) for r in self._all("SELECT * FROM jobs ORDER BY start_at DESC LIMIT ?", (limit,))]

    def active_jobs(self) -> list[dict]:
        q = f"SELECT * FROM jobs WHERE state IN ({','.join('?' * len(ACTIVE_STATES))}) ORDER BY start_at"
        return [_job(r) for r in self._all(q, ACTIVE_STATES)]

    def active_jobs_for(self, broadcast_id: str) -> list[dict]:
        q = (f"SELECT * FROM jobs WHERE broadcast_id = ? AND state IN"
             f" ({','.join('?' * len(ACTIVE_STATES))})")
        return [_job(r) for r in self._all(q, (broadcast_id, *ACTIVE_STATES))]

    def update_job(self, job_id: int, expected_state: str | None = None, **fields) -> bool:
        """Atualiza um job. Com expected_state, só grava se o estado atual ainda for esse
        (evita que o agendador sobrescreva um cancelamento feito ao mesmo tempo).
        Retorna True se a linha foi atualizada."""
        unknown = set(fields) - JOB_FIELDS
        if unknown:
            raise ValueError(f"Campos inválidos: {unknown}")
        if "auto_stop" in fields:
            fields["auto_stop"] = int(fields["auto_stop"])
        fields["updated_at"] = to_iso(utcnow())
        cols = ", ".join(f"{k} = ?" for k in fields)
        sql, params = f"UPDATE jobs SET {cols} WHERE id = ?", [*fields.values(), job_id]
        if expected_state is not None:
            sql += " AND state = ?"
            params.append(expected_state)
        return self._update(sql, params) > 0

    # -------------------------------------------------------------- events
    def log(self, job_id: int | None, level: str, message: str) -> None:
        self._write(
            "INSERT INTO events (ts, job_id, level, message) VALUES (?,?,?,?)",
            (to_iso(utcnow()), job_id, level, message),
        )

    def list_events(self, limit: int = 200) -> list[dict]:
        return [dict(r) for r in self._all("SELECT * FROM events ORDER BY id DESC LIMIT ?", (limit,))]

    # ----------------------------------------------------------- retenção
    def purge_older_than(self, days: int = RETENTION_DAYS) -> tuple[int, int]:
        """Apaga eventos e agendamentos encerrados com mais de `days` dias. Agendamentos ativos ficam.
        Retorna (agendamentos apagados, eventos apagados)."""
        cutoff = to_iso(utcnow() - timedelta(days=days))
        q = f"DELETE FROM jobs WHERE updated_at < ? AND state NOT IN ({','.join('?' * len(ACTIVE_STATES))})"
        with self._lock:
            jobs = self._conn.execute(q, (cutoff, *ACTIVE_STATES)).rowcount
            events = self._conn.execute("DELETE FROM events WHERE ts < ?", (cutoff,)).rowcount
            self._conn.commit()
        return jobs, events

    def clear_all(self) -> None:
        """Apaga todos os agendamentos e o log (usado ao desconectar a conta)."""
        with self._lock:
            self._conn.execute("DELETE FROM jobs")
            self._conn.execute("DELETE FROM events")
            self._conn.commit()
            self._conn.execute("VACUUM")  # não deixa os dados apagados nas páginas livres do arquivo
