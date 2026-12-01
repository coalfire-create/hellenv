"""The hostile environments. Each one is a small, realistic way a user's machine differs from CI."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Variant:
    name: str
    group: str
    why: str                                  # one line: what breaks in the real world
    env: dict = field(default_factory=dict)   # environment overrides ("" removes the variable)
    locale: str | None = None                 # needs this locale installed
    home: str | None = None                   # HOME / TMPDIR become a fresh dir with this name
    workdir: str | None = None                # the project is copied into a dir with this name and run there
    faketime: str | None = None               # absolute time for libfaketime, "YYYY-MM-DD hh:mm:ss"
    clean_env: bool = False                   # start from an almost empty environment


VARIANTS: list[Variant] = [
    # --- text and locale ---------------------------------------------------------------------------
    Variant("turkish-locale", "locale",
            "Turkish has a dotted and a dotless i, so 'TITLE'.lower() and case-insensitive lookups change.",
            env={"LC_ALL": "tr_TR.UTF-8", "LANG": "tr_TR.UTF-8"}, locale="tr_TR.UTF-8"),
    Variant("c-locale", "locale",
            "Servers, cron and Docker often run with LANG=C: no UTF-8, so non-ASCII text crashes or turns to '?'.",
            env={"LC_ALL": "C", "LANG": "C", "PYTHONUTF8": "", "PYTHONIOENCODING": ""}),
    Variant("german-locale", "locale",
            "Germans write 1.234,5: code that parses or prints numbers with the locale gets the comma.",
            env={"LC_ALL": "de_DE.UTF-8", "LANG": "de_DE.UTF-8"}, locale="de_DE.UTF-8"),
    # --- paths ---------------------------------------------------------------------------------------
    Variant("unicode-home", "path",
            "Korean, German and Japanese users have non-ASCII names in their home folder.",
            home="사용자 Müller ユーザー"),
    Variant("spaces-and-emoji-path", "path",
            "Projects live in 'My Projects' or 'Code 🚀'. Unquoted paths in shell calls split on the space.",
            workdir="My Projects 🚀/새 폴더"),
    # --- time zones ------------------------------------------------------------------------------------
    Variant("tz-kiritimati", "timezone",
            "UTC+14: it is already tomorrow there. Code that assumes 'today' in UTC is a day off.",
            env={"TZ": "Pacific/Kiritimati"}),
    Variant("tz-pago-pago", "timezone",
            "UTC-11: the other end of the date line.", env={"TZ": "Pacific/Pago_Pago"}),
    Variant("tz-kathmandu", "timezone",
            "UTC+5:45: offsets are not always whole hours.", env={"TZ": "Asia/Kathmandu"}),
    # --- time travel (needs libfaketime) -------------------------------------------------------------
    Variant("leap-day", "time",
            "29 February: 'same day next year' and day-of-year math break.", faketime="2028-02-29 12:00:00"),
    Variant("new-years-eve", "time",
            "Ten seconds before a new year: anything that reads the clock twice can see two different years.",
            faketime="2026-12-31 23:59:50"),
    Variant("year-2030", "time",
            "Hard-coded years, test fixtures that 'expire', and certificates that run out.",
            faketime="2030-06-15 12:00:00"),
    Variant("year-2038", "time",
            "After 2038-01-19 03:14:07 UTC a signed 32-bit Unix time overflows.",
            faketime="2038-01-19 03:14:30", env={"TZ": "UTC"}),
    # --- environment -------------------------------------------------------------------------------------
    Variant("bare-env", "env",
            "IDEs, cron and systemd start programs with almost no environment variables.",
            clean_env=True),
]


def select(spec: str | None) -> list[Variant]:
    """'all', a comma list of names, or groups like 'time,locale'."""
    if not spec or spec == "all":
        return list(VARIANTS)
    want = {s.strip() for s in spec.split(",") if s.strip()}
    out = [v for v in VARIANTS if v.name in want or v.group in want]
    unknown = want - {v.name for v in VARIANTS} - {v.group for v in VARIANTS}
    if unknown:
        raise SystemExit(f"hellenv: unknown variant(s): {', '.join(sorted(unknown))}. See `hellenv list`.")
    return out
