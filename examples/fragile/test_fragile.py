import datetime
import os
import tempfile

import fragile


def test_greeting_file():
    p = fragile.greeting_file()
    assert open(p, encoding="utf-8").read() == "안녕하세요"


def test_file_count():
    d = tempfile.mkdtemp(dir=os.getcwd())
    open(os.path.join(d, "a"), "w").close()
    assert fragile.file_count(d) == 1


def test_next_year():
    today = datetime.date.today()
    assert fragile.same_day_next_year(today).year == today.year + 1


def test_not_expired():
    assert fragile.expires_soon()


def test_unix_time_positive():
    assert fragile.unix_now_32bit() > 0
