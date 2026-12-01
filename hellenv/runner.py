"""Run a test command once normally, then once per hostile environment, and compare."""
from __future__ import annotations

import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

from .variants import Variant

IGNORE = shutil.ignore_patterns(".tox", ".nox", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache")
FAIL_LINE = re.compile(r"^(FAILED .+|ERROR .+|--- FAIL: .+|\s*✕ .+|\s*● .+ › .+|.*Error: .+|.*Exception: .+)$")


@dataclass
class Result:
    name: str
    group: str
    why: str
    status: str          # PASS, FAIL, SKIP, TIMEOUT
    seconds: float
    detail: str          # skip reason, or the most telling output lines
    tail: str


def _norm_locale(s: str) -> str:
    return s.lower().replace("-", "").replace("_", "")


def available_locales() -> set[str]:
    try:
        out = subprocess.run(["locale", "-a"], capture_output=True, text=True, timeout=10).stdout
    except (OSError, subprocess.SubprocessError):
        return set()
    return {_norm_locale(l.strip()) for l in out.splitlines() if l.strip()}


def faketime_bin() -> str | None:
    return shutil.which("faketime")


def _cmd(command: list[str]) -> tuple[list[str] | str, bool]:
    if len(command) == 1:
        return command[0], True
    return command, False


def _key_lines(text: str, n: int = 6) -> str:
    hits = [l.strip() for l in text.splitlines() if FAIL_LINE.match(l)]
    if hits:
        return "\n".join(dict.fromkeys(hits))[:1200].rsplit("\n", 1)[0] if len(hits) > n else "\n".join(dict.fromkeys(hits))
    return "\n".join(text.strip().splitlines()[-n:])


def run_one(v: Variant | None, command: list[str], project: Path, timeout: int, scratch: Path,
            locales: set[str], fake: str | None) -> Result:
    name, group, why = (v.name, v.group, v.why) if v else ("baseline", "-", "your normal environment")
    if v and v.locale and _norm_locale(v.locale) not in locales:
        return Result(name, group, why, "SKIP", 0, f"locale {v.locale} is not installed", "")
    if v and v.faketime and not fake:
        return Result(name, group, why, "SKIP", 0, "libfaketime is not installed (apt install faketime / brew install libfaketime)", "")
    env = dict(os.environ)
    cwd = project
    if v:
        if v.clean_env:
            keep = ("PATH", "HOME", "SYSTEMROOT", "VIRTUAL_ENV", "PYTHONPATH")
            env = {k: os.environ[k] for k in keep if k in os.environ}
        for k, val in v.env.items():
            if val == "":
                env.pop(k, None)
            else:
                env[k] = val
        if v.home:
            h = scratch / name / v.home
            (h / "tmp").mkdir(parents=True, exist_ok=True)
            env.update(HOME=str(h), USERPROFILE=str(h), TMPDIR=str(h / "tmp"), TEMP=str(h / "tmp"), TMP=str(h / "tmp"))
        if v.workdir:
            cwd = scratch / name / v.workdir / project.name
            shutil.copytree(project, cwd, symlinks=True, ignore=IGNORE)
    cmd, shell = _cmd(command)
    if v and v.faketime:
        if shell:
            cmd = f"{shlex.quote(fake)} {shlex.quote(v.faketime)} {os.environ.get('SHELL', '/bin/sh')} -c {shlex.quote(cmd)}"
        else:
            cmd = [fake, v.faketime, *cmd]
    t = time.time()
    try:
        p = subprocess.run(cmd, shell=shell, cwd=cwd, env=env, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=timeout)
    except subprocess.TimeoutExpired as e:
        out = (e.stdout or "") + (e.stderr or "") if isinstance(e.stdout, str) else ""
        return Result(name, group, why, "TIMEOUT", round(time.time() - t, 1), f"no result after {timeout}s", out[-3000:])
    out = (p.stdout or "") + (p.stderr or "")
    status = "PASS" if p.returncode == 0 else "FAIL"
    return Result(name, group, why, status, round(time.time() - t, 1),
                  "" if status == "PASS" else _key_lines(out), out[-3000:])


def run_all(variants: list[Variant], command: list[str], project: Path, timeout: int, progress=None) -> list[Result]:
    locales, fake = available_locales(), faketime_bin()
    with tempfile.TemporaryDirectory(prefix="hellenv-") as d:
        scratch = Path(d)
        base = run_one(None, command, project, timeout, scratch, locales, fake)
        if progress:
            progress(base)
        results = [base]
        if base.status != "PASS":
            return results
        for v in variants:
            r = run_one(v, command, project, timeout, scratch, locales, fake)
            if progress:
                progress(r)
            results.append(r)
    return results
