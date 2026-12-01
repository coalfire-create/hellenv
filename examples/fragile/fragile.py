"""A tiny module with the bugs hellenv is built to find. Every function passes on a normal CI runner."""
import datetime
import os
import subprocess
import time


def greeting_file() -> str:
    path = os.path.join(os.path.expanduser("~"), "greeting.txt")
    with open(path, "w") as f:                            # default encoding follows the locale
        f.write("안녕하세요")
    return path


def file_count(folder: str) -> int:
    return int(subprocess.check_output(f"ls {folder} | wc -l", shell=True))   # unquoted path


def same_day_next_year(d: datetime.date) -> datetime.date:
    return d.replace(year=d.year + 1)                     # 29 Feb -> ValueError


def expires_soon(expiry_year: int = 2029) -> bool:
    return datetime.date.today().year <= expiry_year      # fixture that silently expires


def unix_now_32bit() -> int:
    import struct
    return struct.unpack("i", struct.pack("i", int(time.time())))[0]   # overflows in 2038
