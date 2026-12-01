# hellenv

[![tests](https://github.com/coalfire-create/hellenv/actions/workflows/test.yml/badge.svg)](https://github.com/coalfire-create/hellenv/actions/workflows/test.yml) ![deps](https://img.shields.io/badge/dependencies-0-brightgreen) ![license](https://img.shields.io/badge/license-MIT-lightgrey)

**Your tests pass in CI. Do they pass on your users' machines?**

CI runs in one tidy environment: English locale, UTC, an ASCII path, today's date. Your users have Turkish
laptops, home folders named `김민준`, projects in `My Projects 🚀`, live at UTC+14, and will still be running
your code in 2038. `hellenv` runs your test command once normally, then once in each of those worlds, and
tells you which one broke it.

```yaml
# .github/workflows/hellenv.yml
on: [push, pull_request]
jobs:
  hellenv:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: pip install -e . pytest
      - uses: coalfire-create/hellenv@v0
        with:
          command: pytest -q
```

Or locally, with any language's test command:

```bash
pip install git+https://github.com/coalfire-create/hellenv
hellenv -- pytest -q
hellenv --only time,locale -- npm test
hellenv list
```

```
hellenv: `pytest -q` in 13 hostile environments

  ✓ PASS    baseline                  0.2s
  ✓ PASS    turkish-locale            0.1s
  ✗ FAIL    spaces-and-emoji-path     0.1s
  ✓ PASS    tz-kiritimati             0.1s
  ✗ FAIL    leap-day                  0.1s
  ✗ FAIL    year-2038                 0.1s
  ...

✗ spaces-and-emoji-path: Projects live in 'My Projects' or 'Code 🚀'. Unquoted paths in shell calls split on the space.
    FAILED test_fragile.py::test_file_count - AssertionError: assert 0 == 1
```

## The environments

| group | environment | what breaks in the real world |
|---|---|---|
| locale | `turkish-locale` | Turkish has a dotted and a dotless i: case-insensitive lookups change |
| | `c-locale` | servers, cron and Docker run with `LANG=C`: no UTF-8 |
| | `german-locale` | `1.234,5`: locale-aware number parsing and printing |
| path | `unicode-home` | home folders named `사용자 Müller ユーザー` |
| | `spaces-and-emoji-path` | the project lives in `My Projects 🚀/새 폴더`; unquoted shell paths split |
| timezone | `tz-kiritimati` | UTC+14: it is already tomorrow |
| | `tz-pago-pago` | UTC-11: the other side of the date line |
| | `tz-kathmandu` | UTC+5:45: offsets are not whole hours |
| time | `leap-day` | 29 February 2028: "same day next year" raises |
| | `new-years-eve` | 23:59:50 on 31 December: the year changes mid-test |
| | `year-2030` | hard-coded years and fixtures that quietly expire |
| | `year-2038` | signed 32-bit Unix time overflows after 03:14:07 UTC, 19 January 2038 |
| env | `bare-env` | IDEs, cron and systemd start programs with almost no environment |

Time travel uses [libfaketime](https://github.com/wolfcw/libfaketime) (installed by the action on Linux;
`brew install libfaketime` on macOS). Environments that cannot run on your machine are skipped and listed.

## How it decides

- The normal run must pass first. Otherwise nothing else runs: a failure only means something next to a pass.
- Every environment runs the same command with one thing changed, so a failure points at that one thing.
- The action fails the job when an environment breaks the tests (`fail-on-break: "false"` to report only),
  and writes a summary table to the job page.

## What it does not do

- It does not fix anything, and some failures are in the tests rather than the code (a fixture dated 2029
  is a test that expires, not a product bug). Both are worth knowing.
- Python 3.7+ switches the C locale to UTF-8 by itself, so `c-locale` rarely breaks Python; it does break
  other runtimes.
- libfaketime does not reach statically linked binaries or programs that read the time another way.

## 한국어 요약

CI는 영어 로케일, UTC, 영문 경로, 오늘 날짜라는 깨끗한 환경에서만 돌아요. 실제 사용자는 터키어 노트북,
`김민준` 같은 한글 사용자 폴더, `My Projects 🚀` 같은 경로, UTC+14 시간대에 살고, 2038년에도 그 코드를 써요.
hellenv는 테스트를 평소대로 한 번, 그런 환경마다 한 번씩 돌려서 어디서 깨지는지 알려 줘요.

## License

MIT. Author: Jeonghan Lee ([ORCID 0009-0002-3455-4776](https://orcid.org/0009-0002-3455-4776)).
