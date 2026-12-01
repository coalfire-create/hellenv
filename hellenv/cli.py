"""hellenv - run your tests in the environments your users actually have.

  hellenv -- pytest -q                    every hostile environment
  hellenv --only time,locale -- npm test  just some groups (locale, path, timezone, time, env)
  hellenv list                            what each environment does and why
  hellenv --json out.json -- go test ./...

Your command runs once normally first. If that fails, nothing else runs: a failure in a hostile
environment only means something when the normal run passes.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from . import __version__
from .runner import Result, available_locales, faketime_bin, run_all
from .variants import VARIANTS, select

ICON = {"PASS": "✓", "FAIL": "✗", "SKIP": "–", "TIMEOUT": "⏱"}


def line(r: Result, color: bool) -> str:
    c = {"PASS": "\033[32m", "FAIL": "\033[31m", "SKIP": "\033[90m", "TIMEOUT": "\033[33m"}[r.status] if color else ""
    z = "\033[0m" if color else ""
    s = f"  {c}{ICON[r.status]} {r.status:<7}{z} {r.name:<22} {r.seconds:>6.1f}s"
    if r.status == "SKIP":
        s += f"  ({r.detail})"
    return s


def markdown(results: list[Result], command: str) -> str:
    fails = [r for r in results if r.status in ("FAIL", "TIMEOUT")]
    out = [f"### hellenv: {len(fails)} hostile environment{'s' if len(fails) != 1 else ''} broke `{command}`", "",
           "| | environment | what it simulates | time |", "|---|---|---|---:|"]
    for r in results:
        out.append(f"| {ICON[r.status]} {r.status} | `{r.name}` | {r.why if r.status != 'SKIP' else 'skipped: ' + r.detail} | {r.seconds:.1f}s |")
    for r in fails:
        out += ["", f"<details><summary><b>{r.name}</b>: {r.why}</summary>", "", "```", r.detail or r.tail[-1500:], "```",
                "</details>"]
    out += ["", "_[hellenv](https://github.com/coalfire-create/hellenv)_"]
    return "\n".join(out)


def cmd_list() -> int:
    locs, fake = available_locales(), faketime_bin()
    print("Environments (✓ = can run on this machine):\n")
    for v in VARIANTS:
        ok = not (v.locale and v.locale.lower().replace("-", "").replace("_", "") not in locs) and not (v.faketime and not fake)
        print(f"  {'✓' if ok else '–'} {v.name:<22} [{v.group}]  {v.why}")
    if not fake:
        print("\n  Time travel needs libfaketime: `sudo apt install faketime` or `brew install libfaketime`.")
    return 0


def main(argv: list[str] | None = None) -> int:
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv[:1] == ["list"]:
        return cmd_list()
    if "--" in argv:
        i = argv.index("--")
        opts, command = argv[:i], argv[i + 1:]
    else:
        opts, command = argv, []
    ap = argparse.ArgumentParser(prog="hellenv", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--version", action="version", version=f"hellenv {__version__}")
    ap.add_argument("--only", help="comma-separated environment names or groups")
    ap.add_argument("--skip", help="comma-separated environment names or groups to leave out")
    ap.add_argument("-C", "--project", default=".", help="project folder (default: current)")
    ap.add_argument("--timeout", type=int, default=900, help="seconds per run")
    ap.add_argument("--json")
    ap.add_argument("--no-fail", action="store_true", help="exit 0 even if an environment breaks the tests")
    a = ap.parse_args(opts)
    if not command:
        ap.error("give the test command after --, e.g. hellenv -- pytest -q")
    variants = select(a.only)
    if a.skip:
        drop = {v.name for v in select(a.skip)}
        variants = [v for v in variants if v.name not in drop]
    color = sys.stdout.isatty()
    cmd_str = " ".join(command)
    print(f"hellenv: `{cmd_str}` in {len(variants)} hostile environments\n")
    results = run_all(variants, command, Path(a.project).resolve(), a.timeout,
                      progress=lambda r: print(line(r, color), flush=True))
    if results[0].status != "PASS":
        print("\nThe normal run fails, so there is nothing to compare. Last lines:\n")
        print(results[0].tail[-2000:])
        return 2
    fails = [r for r in results if r.status in ("FAIL", "TIMEOUT")]
    print()
    for r in fails:
        print(f"✗ {r.name}: {r.why}")
        for l in (r.detail or "").splitlines()[:8]:
            print(f"    {l}")
        print()
    ran = sum(r.status != "SKIP" for r in results[1:])
    print(f"{len(fails)} of {ran} hostile environments broke the tests."
          + ("" if fails else " Your code travels well."))
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(markdown(results, cmd_str) + "\n")
    if a.json:
        Path(a.json).write_text(json.dumps([r.__dict__ for r in results], ensure_ascii=False, indent=1), encoding="utf-8")
    return 1 if fails and not a.no_fail else 0


if __name__ == "__main__":
    sys.exit(main())
