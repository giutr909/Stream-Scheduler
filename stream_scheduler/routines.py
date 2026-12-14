"""Rotinas: transmissões recorrentes (ex.: toda terça e quinta, das 19:30 às 21:00).

Uma rotina não é uma transmissão: é a receita para criá-las. O agendador (scheduler.py)
cria no YouTube, com antecedência configurável, uma transmissão para cada ocorrência e
agenda o início (e o encerramento) automático dela como qualquer outro agendamento.

Os horários da rotina são do fuso configurado no computador (como o resto do app), então a
rotina continua "às 19:30" mesmo quando o fuso muda de horário de verão.

Modelos de título/descrição: marcadores como {data} ou {hora} são trocados pelos valores da
ocorrência. A troca é feita por uma expressão regular com uma lista fechada de nomes; o texto
nunca passa por str.format (que permitiria acessar atributos, ex.: {0.__class__}).
"""

from __future__ import annotations

import re
from datetime import date, datetime, time, timedelta, timezone

from . import i18n

MAX_ROUTINES = 50
MAX_AHEAD_HOURS = 168  # cria a transmissão no YouTube até 7 dias antes
TITLE_MAX = 100  # limite do YouTube
DESCRIPTION_MAX = 5000

_TIME_RE = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")
_TOKEN_RE = re.compile(r"\{([A-Za-z_ñ]{1,20})\}")
# O YouTube recusa < e > em títulos e descrições.
_FORBIDDEN = str.maketrans({"<": "‹", ">": "›"})

_MONTHS = {
    "pt-BR": ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro",
              "outubro", "novembro", "dezembro"],
    "en": ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
           "November", "December"],
    "es": ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
           "noviembre", "diciembre"],
}
# Segunda = 0 ... domingo = 6 (como datetime.weekday()).
_WEEKDAYS = {
    "pt-BR": ["segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira", "sábado", "domingo"],
    "en": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
    "es": ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"],
}

# Nome canônico -> apelidos aceitos (português, inglês e espanhol valem em qualquer idioma).
TOKENS = {
    "date": ("data", "date", "fecha"),
    "time": ("hora", "time"),
    "end": ("fim", "end", "fin"),
    "weekday": ("dia_semana", "weekday"),
    "day": ("dia", "day"),
    "month": ("mes", "month"),
    "month_name": ("mes_nome", "month_name", "nombre_mes"),
    "year": ("ano", "year", "año", "anio"),
    "n": ("n", "num", "numero", "number"),
}
_ALIAS = {alias: canon for canon, aliases in TOKENS.items() for alias in aliases}


def parse_hhmm(value: str) -> time:
    m = _TIME_RE.match(value or "")
    if not m:
        raise ValueError("hora inválida (use HH:MM)")
    return time(int(m.group(1)), int(m.group(2)))


def duration_minutes(start: str, end: str | None) -> int | None:
    """Duração em minutos; término menor que o início passa da meia-noite (ex.: 23:00–01:00)."""
    if not end:
        return None
    s, e = parse_hhmm(start), parse_hhmm(end)
    mins = (e.hour * 60 + e.minute - s.hour * 60 - s.minute) % (24 * 60)
    return mins or None


def _local(d: date, t: time) -> datetime:
    """Data/hora no fuso do computador (respeita horário de verão) já convertida para UTC."""
    return datetime(d.year, d.month, d.day, t.hour, t.minute).astimezone().astimezone(timezone.utc)


def occurrences(routine: dict, after: datetime, until: datetime, limit: int = 100) -> list[tuple[datetime, datetime | None]]:
    """Ocorrências (início, término) da rotina com after < início <= until, em UTC, em ordem."""
    weekdays = set(routine["weekdays"])
    if not weekdays:
        return []
    start_t = parse_hhmm(routine["start_time"])
    dur = duration_minutes(routine["start_time"], routine.get("end_time"))
    out = []
    # Começa um dia antes (diferença de fuso) e vai até um dia depois do limite.
    day = after.astimezone().date() - timedelta(days=1)
    last = until.astimezone().date() + timedelta(days=1)
    while day <= last and len(out) < limit:
        if day.weekday() in weekdays:
            start = _local(day, start_t)
            if after < start <= until:
                out.append((start, start + timedelta(minutes=dur) if dur else None))
        day += timedelta(days=1)
    return out


def occurrence_on(routine: dict, day: date) -> tuple[datetime, datetime | None]:
    """Início e término (UTC) da rotina numa data local, com os horários atuais da rotina."""
    start = _local(day, parse_hhmm(routine["start_time"]))
    dur = duration_minutes(routine["start_time"], routine.get("end_time"))
    return start, start + timedelta(minutes=dur) if dur else None


def next_occurrences(routine: dict, now: datetime, count: int = 5) -> list[tuple[datetime, datetime | None]]:
    return occurrences(routine, now, now + timedelta(days=7 * count + 1), limit=count)


def render(template: str, start: datetime, end: datetime | None, number: int, lang: str | None = None,
           max_len: int | None = None) -> str:
    """Troca os marcadores do modelo pelos dados da ocorrência (no fuso do computador)."""
    lang = lang or i18n.get_language()
    loc_start = start.astimezone()
    loc_end = end.astimezone() if end else None
    if lang == "en":
        date_txt = loc_start.strftime("%m/%d/%Y")
    else:
        date_txt = loc_start.strftime("%d/%m/%Y")
    values = {
        "date": date_txt,
        "time": loc_start.strftime("%H:%M"),
        "end": loc_end.strftime("%H:%M") if loc_end else "",
        "weekday": _WEEKDAYS[lang][loc_start.weekday()],
        "day": f"{loc_start.day:02d}",
        "month": f"{loc_start.month:02d}",
        "month_name": _MONTHS[lang][loc_start.month - 1],
        "year": str(loc_start.year),
        "n": str(number),
    }

    def sub(m: re.Match) -> str:
        canon = _ALIAS.get(m.group(1).lower())
        return values[canon] if canon else m.group(0)

    text = _TOKEN_RE.sub(sub, template).translate(_FORBIDDEN)
    if max_len is not None and len(text) > max_len:
        text = text[: max_len - 1].rstrip() + "…"
    return text


def render_title(template: str, start: datetime, end: datetime | None, number: int) -> str:
    title = " ".join(render(template, start, end, number).split())  # sem quebras de linha
    if len(title) > TITLE_MAX:
        title = title[: TITLE_MAX - 1].rstrip() + "…"
    return title


def render_description(template: str, start: datetime, end: datetime | None, number: int) -> str:
    return render(template, start, end, number, max_len=DESCRIPTION_MAX)
