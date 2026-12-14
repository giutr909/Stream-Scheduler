"""Persistência local (SQLite) dos agendamentos, das rotinas e do log de eventos."""

import sqlite3
import threading
from datetime import timedelta
from pathlib import Path

from .i18n import tr
from .security import restrict_file_to_owner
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
CREATE INDEX IF NOT EXISTS jobs_broadcast ON jobs(broadcast_id);
CREATE INDEX IF NOT EXISTS jobs_start ON jobs(start_at);
CREATE TABLE IF NOT EXISTS events (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    ts       TEXT    NOT NULL,
    job_id   INTEGER,
    level    TEXT    NOT NULL,
    message  TEXT    NOT NULL
);
CREATE INDEX IF NOT EXISTS events_ts ON events(ts);
CREATE TABLE IF NOT EXISTS routines (
    id                   INTEGER PRIMARY KEY AUTOINCREMENT,
    name                 TEXT    NOT NULL,
    enabled              INTEGER NOT NULL DEFAULT 1,
    weekdays             TEXT    NOT NULL,          -- "0,2,4" (segunda = 0 ... domingo = 6)
    start_time           TEXT    NOT NULL,          -- "HH:MM" no fuso do computador
    end_time             TEXT,
    title_template       TEXT    NOT NULL,
    description_template TEXT    NOT NULL DEFAULT '',
    privacy              TEXT    NOT NULL DEFAULT 'private',
    latency              TEXT    NOT NULL DEFAULT 'normal',
    made_for_kids        INTEGER NOT NULL DEFAULT 0,
    enable_dvr           INTEGER NOT NULL DEFAULT 1,
    stream_id            TEXT    NOT NULL,
    auto_stop            INTEGER NOT NULL DEFAULT 0,
    wait_minutes         INTEGER NOT NULL DEFAULT 15,
    ahead_hours          INTEGER NOT NULL DEFAULT 24,
    next_number          INTEGER NOT NULL DEFAULT 1,
    playlist_ids         TEXT    NOT NULL DEFAULT '',   -- "PLa,PLb": playlists onde cada transmissão entra
    last_error           TEXT,
    created_at           TEXT    NOT NULL,
    updated_at           TEXT    NOT NULL
);
-- Uma linha por ocorrência criada: o UNIQUE garante que a mesma ocorrência nunca gera
-- duas transmissões, mesmo com o app reiniciado no meio da criação.
CREATE TABLE IF NOT EXISTS routine_runs (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    routine_id    INTEGER NOT NULL,
    occurrence_at TEXT    NOT NULL,
    number        INTEGER NOT NULL,
    broadcast_id  TEXT,
    job_id        INTEGER,
    state         TEXT    NOT NULL DEFAULT 'creating',  -- creating | created | failed
    message       TEXT,
    created_at    TEXT    NOT NULL,
    UNIQUE (routine_id, occurrence_at)
);
-- Miniaturas das rotinas, já regravadas em JPEG (imaging.prepare_thumbnail).
-- slot: 'all' (todas as transmissões) ou '0'..'6' (só naquele dia da semana; segunda = 0).
CREATE TABLE IF NOT EXISTS routine_thumbs (
    routine_id  INTEGER NOT NULL,
    slot        TEXT    NOT NULL,
    data        BLOB    NOT NULL,
    mimetype    TEXT    NOT NULL,
    updated_at  TEXT    NOT NULL,
    PRIMARY KEY (routine_id, slot)
);
"""

JOB_FIELDS = {"title", "start_at", "end_at", "auto_stop", "wait_minutes", "state", "message"}
ROUTINE_FIELDS = {
    "name", "enabled", "weekdays", "start_time", "end_time", "title_template", "description_template", "privacy",
    "latency", "made_for_kids", "enable_dvr", "stream_id", "auto_stop", "wait_minutes", "ahead_hours",
    "next_number", "last_error", "playlist_ids",
}
# Colunas acrescentadas depois da primeira versão da tabela (bancos antigos ganham com ALTER TABLE).
_ROUTINE_MIGRATIONS = {"playlist_ids": "TEXT NOT NULL DEFAULT ''"}
_ROUTINE_BOOLS = ("enabled", "made_for_kids", "enable_dvr", "auto_stop")


def _job(row) -> dict | None:
    if row is None:
        return None
    d = dict(row)
    d["auto_stop"] = bool(d["auto_stop"])
    return d


def _routine(row) -> dict | None:
    if row is None:
        return None
    d = dict(row)
    for k in _ROUTINE_BOOLS:
        d[k] = bool(d[k])
    d["weekdays"] = [int(x) for x in d["weekdays"].split(",") if x != ""]
    d["playlist_ids"] = [x for x in (d.get("playlist_ids") or "").split(",") if x]
    return d


def _routine_values(fields: dict) -> dict:
    out = dict(fields)
    for k in _ROUTINE_BOOLS:
        if k in out:
            out[k] = int(bool(out[k]))
    if "weekdays" in out:
        out["weekdays"] = ",".join(str(int(d)) for d in sorted(set(out["weekdays"])))
    if "playlist_ids" in out:
        out["playlist_ids"] = ",".join(dict.fromkeys(out["playlist_ids"]))  # sem repetidas, na ordem
    return out


class Store:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(path), check_same_thread=False)
        restrict_file_to_owner(path)
        self._conn.row_factory = sqlite3.Row
        self._lock = threading.Lock()
        with self._lock:
            self._conn.executescript(SCHEMA)
            cols = {r[1] for r in self._conn.execute("PRAGMA table_info(routines)")}
            for col, decl in _ROUTINE_MIGRATIONS.items():
                if col not in cols:
                    self._conn.execute(f"ALTER TABLE routines ADD COLUMN {col} {decl}")
            # Criação interrompida (app fechado no meio): não tenta de novo para não duplicar
            # uma transmissão que talvez já exista no YouTube.
            self._conn.execute(
                "UPDATE routine_runs SET state = 'failed', message = ? WHERE state = 'creating'",
                (tr("Criação interrompida (o app foi fechado); confira no YouTube"),))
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

    def cancel_pending_jobs(self, job_ids: list[int], message: str) -> int:
        """Cancela os agendamentos que ainda não começaram (estado pending)."""
        if not job_ids:
            return 0
        q = (f"UPDATE jobs SET state = 'cancelled', message = ?, updated_at = ?"
             f" WHERE state = 'pending' AND id IN ({','.join('?' * len(job_ids))})")
        return self._update(q, (message, to_iso(utcnow()), *job_ids))

    def reactivate_jobs(self, job_ids: list[int], cancelled_messages: list[str]) -> int:
        """Volta para pending os agendamentos futuros cancelados por uma pausa de rotina
        (identificados pela mensagem), se a transmissão não tiver outro agendamento ativo."""
        if not job_ids or not cancelled_messages:
            return 0
        now = to_iso(utcnow())
        active = ",".join("?" * len(ACTIVE_STATES))
        q = (f"UPDATE jobs SET state = 'pending', message = ?, updated_at = ? WHERE state = 'cancelled'"
             f" AND message IN ({','.join('?' * len(cancelled_messages))}) AND start_at > ?"
             f" AND id IN ({','.join('?' * len(job_ids))})"
             f" AND NOT EXISTS (SELECT 1 FROM jobs j2 WHERE j2.broadcast_id = jobs.broadcast_id"
             f" AND j2.state IN ({active}))")
        return self._update(q, (tr("Aguardando horário"), now, *cancelled_messages, now, *job_ids, *ACTIVE_STATES))

    # ------------------------------------------------------------- routines
    def add_routine(self, **fields) -> dict:
        unknown = set(fields) - ROUTINE_FIELDS
        if unknown:
            raise ValueError(f"Campos inválidos: {unknown}")
        now = to_iso(utcnow())
        values = {**_routine_values(fields), "created_at": now, "updated_at": now}
        cols = ", ".join(values)
        rid = self._write(f"INSERT INTO routines ({cols}) VALUES ({','.join('?' * len(values))})",
                          tuple(values.values()))
        return self.get_routine(rid)

    def update_routine(self, routine_id: int, **fields) -> bool:
        unknown = set(fields) - ROUTINE_FIELDS
        if unknown:
            raise ValueError(f"Campos inválidos: {unknown}")
        values = _routine_values(fields)
        if set(fields) - {"last_error"}:  # só o aviso/erro do agendador não conta como edição
            values["updated_at"] = to_iso(utcnow())
        cols = ", ".join(f"{k} = ?" for k in values)
        return self._update(f"UPDATE routines SET {cols} WHERE id = ?", (*values.values(), routine_id)) > 0

    def get_routine(self, routine_id: int) -> dict | None:
        rows = self._all("SELECT * FROM routines WHERE id = ?", (routine_id,))
        return _routine(rows[0]) if rows else None

    def list_routines(self, enabled_only: bool = False) -> list[dict]:
        q = "SELECT * FROM routines" + (" WHERE enabled = 1" if enabled_only else "") + " ORDER BY name COLLATE NOCASE"
        return [_routine(r) for r in self._all(q)]

    def count_routines(self) -> int:
        return self._all("SELECT COUNT(*) FROM routines")[0][0]

    def delete_routine(self, routine_id: int) -> bool:
        with self._lock:
            n = self._conn.execute("DELETE FROM routines WHERE id = ?", (routine_id,)).rowcount
            self._conn.execute("DELETE FROM routine_runs WHERE routine_id = ?", (routine_id,))
            self._conn.execute("DELETE FROM routine_thumbs WHERE routine_id = ?", (routine_id,))
            self._conn.commit()
        return n > 0

    # ------------------------------------------------------- miniaturas das rotinas
    def set_routine_thumb(self, routine_id: int, slot: str, data: bytes, mimetype: str) -> None:
        self._write("INSERT OR REPLACE INTO routine_thumbs (routine_id, slot, data, mimetype, updated_at)"
                    " VALUES (?,?,?,?,?)", (routine_id, slot, data, mimetype, to_iso(utcnow())))

    def delete_routine_thumb(self, routine_id: int, slot: str) -> bool:
        return self._update("DELETE FROM routine_thumbs WHERE routine_id = ? AND slot = ?", (routine_id, slot)) > 0

    def get_routine_thumb(self, routine_id: int, slot: str) -> tuple[bytes, str] | None:
        rows = self._all("SELECT data, mimetype FROM routine_thumbs WHERE routine_id = ? AND slot = ?",
                         (routine_id, slot))
        return (bytes(rows[0][0]), rows[0][1]) if rows else None

    def routine_thumb_for(self, routine_id: int, weekday: int) -> tuple[bytes, str] | None:
        """Miniatura de uma ocorrência: a do dia da semana, ou a geral."""
        return self.get_routine_thumb(routine_id, str(weekday)) or self.get_routine_thumb(routine_id, "all")

    def routine_thumb_slots(self) -> dict[int, list[str]]:
        """Quais miniaturas cada rotina tem (sem ler as imagens)."""
        out: dict[int, list[str]] = {}
        for rid, slot in self._all("SELECT routine_id, slot FROM routine_thumbs ORDER BY routine_id, slot"):
            out.setdefault(rid, []).append(slot)
        return out

    def reserve_run(self, routine_id: int, occurrence_at: str) -> tuple[int, int] | None:
        """Reserva uma ocorrência antes de criar a transmissão e pega o próximo número ({n}).
        Retorna (id da reserva, número) ou None se a ocorrência já foi tratada."""
        with self._lock:
            row = self._conn.execute("SELECT next_number FROM routines WHERE id = ?", (routine_id,)).fetchone()
            if row is None:
                return None
            number = row[0]
            cur = self._conn.execute(
                "INSERT OR IGNORE INTO routine_runs (routine_id, occurrence_at, number, state, created_at)"
                " VALUES (?,?,?,'creating',?)", (routine_id, occurrence_at, number, to_iso(utcnow())))
            if cur.rowcount == 0:
                self._conn.rollback()
                return None
            self._conn.execute("UPDATE routines SET next_number = next_number + 1 WHERE id = ?", (routine_id,))
            self._conn.commit()
            return cur.lastrowid, number

    def release_run(self, run_id: int, routine_id: int, number: int) -> None:
        """Desfaz uma reserva cuja transmissão não chegou a ser criada (será tentada de novo)."""
        with self._lock:
            self._conn.execute("DELETE FROM routine_runs WHERE id = ? AND broadcast_id IS NULL", (run_id,))
            # Devolve o número se nenhuma outra ocorrência o usou depois.
            self._conn.execute("UPDATE routines SET next_number = ? WHERE id = ? AND next_number = ?",
                               (number, routine_id, number + 1))
            self._conn.commit()

    def finish_run(self, run_id: int, state: str, message: str | None = None,
                   broadcast_id: str | None = None, job_id: int | None = None) -> None:
        self._update("UPDATE routine_runs SET state = ?, message = ?, broadcast_id = COALESCE(?, broadcast_id),"
                     " job_id = COALESCE(?, job_id) WHERE id = ?", (state, message, broadcast_id, job_id, run_id))

    def handled_occurrences(self, routine_id: int, since: str) -> set[str]:
        rows = self._all("SELECT occurrence_at FROM routine_runs WHERE routine_id = ? AND occurrence_at >= ?",
                         (routine_id, since))
        return {r[0] for r in rows}

    def future_runs(self, routine_id: int, after: str) -> list[dict]:
        return [dict(r) for r in self._all(
            "SELECT * FROM routine_runs WHERE routine_id = ? AND occurrence_at > ? AND state != 'creating'"
            " ORDER BY occurrence_at", (routine_id, after))]

    def move_run(self, run_id: int, occurrence_at: str) -> bool:
        """Muda o horário registrado de uma ocorrência (rotina com horário alterado).
        Retorna False se já existe outra ocorrência registrada nesse horário."""
        with self._lock:
            try:
                n = self._conn.execute("UPDATE routine_runs SET occurrence_at = ? WHERE id = ?",
                                       (occurrence_at, run_id)).rowcount
            except sqlite3.IntegrityError:
                self._conn.rollback()
                return False
            self._conn.commit()
            return n > 0

    def touch_routine(self, routine_id: int) -> None:
        """Marca a rotina como recém-alterada (o agendador espera alguns segundos antes de usá-la)."""
        self._update("UPDATE routines SET updated_at = ? WHERE id = ?", (to_iso(utcnow()), routine_id))

    def forget_run(self, run_id: int) -> None:
        """Apaga o registro de uma ocorrência: a rotina volta a criar a transmissão dessa data."""
        self._update("DELETE FROM routine_runs WHERE id = ?", (run_id,))

    def routine_job_ids(self, routine_id: int) -> list[int]:
        rows = self._all("SELECT job_id FROM routine_runs WHERE routine_id = ? AND job_id IS NOT NULL", (routine_id,))
        return [r[0] for r in rows]

    def recent_runs(self, limit_per_routine: int = 3) -> dict[int, list[dict]]:
        """Últimas ocorrências de cada rotina (para a tela de Rotinas), numa única consulta."""
        rows = self._all(
            "SELECT * FROM (SELECT r.*, ROW_NUMBER() OVER (PARTITION BY routine_id ORDER BY occurrence_at DESC) AS rn"
            " FROM routine_runs r) WHERE rn <= ? ORDER BY occurrence_at DESC", (limit_per_routine,))
        out: dict[int, list[dict]] = {}
        for r in rows:
            d = dict(r)
            d.pop("rn", None)
            out.setdefault(d["routine_id"], []).append(d)
        return out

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
            self._conn.execute("DELETE FROM routine_runs WHERE occurrence_at < ?", (cutoff,))
            self._conn.commit()
        return jobs, events

    def clear_all(self) -> None:
        """Apaga agendamentos, rotinas e o log (usado ao desconectar a conta)."""
        with self._lock:
            self._conn.execute("DELETE FROM jobs")
            self._conn.execute("DELETE FROM routines")
            self._conn.execute("DELETE FROM routine_runs")
            self._conn.execute("DELETE FROM routine_thumbs")
            self._conn.execute("DELETE FROM events")
            self._conn.commit()
            self._conn.execute("VACUUM")  # não deixa os dados apagados nas páginas livres do arquivo
