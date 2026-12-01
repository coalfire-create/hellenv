import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from hellenv.cli import markdown  # noqa: E402
from hellenv.runner import run_all  # noqa: E402
from hellenv.variants import VARIANTS, select  # noqa: E402

PY = sys.executable


def project(code: str) -> Path:
    d = Path(tempfile.mkdtemp())
    (d / "check.py").write_text(code, encoding="utf-8")
    return d


class Select(unittest.TestCase):
    def test_groups_and_names(self):
        self.assertEqual(len(select("all")), len(VARIANTS))
        self.assertTrue(all(v.group == "time" for v in select("time")))
        self.assertEqual([v.name for v in select("tz-kathmandu")], ["tz-kathmandu"])
        with self.assertRaises(SystemExit):
            select("nope")

    def test_every_variant_explains_itself(self):
        self.assertTrue(all(len(v.why) > 20 for v in VARIANTS))


class Runner(unittest.TestCase):
    def test_baseline_failure_stops(self):
        res = run_all(select("timezone"), [PY, "-c", "raise SystemExit(1)"], project(""), 60)
        self.assertEqual([r.status for r in res], ["FAIL"])

    def test_timezone_is_applied(self):
        code = "import os,sys; sys.exit(0 if os.environ.get('TZ','').startswith('Asia') is False else 3)"
        res = {r.name: r.status for r in run_all(select("tz-kathmandu"), [PY, "-c", code], project(""), 60)}
        self.assertEqual(res["tz-kathmandu"], "FAIL")

    def test_paths(self):
        code = "import os,sys; sys.exit(3 if ' ' in os.getcwd() else 0)"
        res = {r.name: r.status for r in run_all(select("spaces-and-emoji-path"), [PY, "check.py"], project(code), 60)}
        self.assertEqual(res["spaces-and-emoji-path"], "FAIL")
        code = "import os,sys; sys.exit(3 if not os.path.expanduser('~').isascii() else 0)"
        res = {r.name: r.status for r in run_all(select("unicode-home"), [PY, "check.py"], project(code), 60)}
        self.assertEqual(res["unicode-home"], "FAIL")

    def test_bare_env(self):
        os.environ["HELLENV_TEST_MARK"] = "1"
        code = "import os,sys; sys.exit(0 if os.environ.get('HELLENV_TEST_MARK') else 3)"
        res = {r.name: r.status for r in run_all(select("bare-env"), [PY, "-c", code], project(""), 60)}
        self.assertEqual(res["bare-env"], "FAIL")

    def test_time_travel_or_skip(self):
        code = "import time,sys; sys.exit(3 if time.gmtime().tm_year == 2038 else 0)"
        r = {r.name: r for r in run_all(select("year-2038"), [PY, "-c", code], project(""), 60)}["year-2038"]
        self.assertIn(r.status, ("FAIL", "SKIP"))
        if r.status == "SKIP":
            self.assertIn("faketime", r.detail)

    def test_markdown(self):
        res = run_all(select("tz-kathmandu"), [PY, "-c", "pass"], project(""), 60)
        md = markdown(res, "pytest")
        self.assertIn("0 hostile environments broke", md)


if __name__ == "__main__":
    unittest.main()
