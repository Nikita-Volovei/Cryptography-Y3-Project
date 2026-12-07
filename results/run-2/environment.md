# Environment 2 — desktop PC

Measurement environment for `results/run-2/raw.csv`.

## Hardware

| | |
|---|---|
| Machine type | Desktop PC |
| CPU | AMD Ryzen 7 5700X, 3.40 GHz base |
| CPU identification | AMD64 Family 25 Model 33 Stepping 2 — Zen 3 microarchitecture ("Vermeer"), 7 nm |
| Cores / threads | 8 cores / 16 logical processors |
| Cache | 4 MB L2, 32 MB L3 |
| RAM | 15.93 GiB usable — 2 × 8 GB DDR4, 3000 MT/s, dual channel |
| Power | Mains. No battery device is present (`Win32_Battery` returns nothing), so the "same machine on battery" comparison is not available on this machine |

## Software

| | |
|---|---|
| OS | Windows 11 Home, build 26300, x86-64 |
| Python | 3.11.9 (`tags/v3.11.9:de54cf5`, 2 Apr 2024, MSC v.1938 64-bit) |
| cryptography | 51.0.1 |
| OpenSSL backend | OpenSSL 4.1.1, 1 Dec 2026 |
| Install method | Project virtual environment (`.venv/`). The venv was carried over from environment 1 with its packages intact and re-pointed at this machine's interpreter with `python -m venv --upgrade`, so both environments run byte-identical package builds |

The interpreter is the official Python Software Foundation CPython 3.11.9
build, installed to `%LOCALAPPDATA%\Programs\Python\Python311`. It is not
registered with Windows, so it is not on `PATH` and there is no `py` launcher —
invoke it as `.\.venv\Scripts\python.exe`.

## Run

| | |
|---|---|
| Command | `python bench_NV.py results/run-2` (the script was named `my_project.py` when these measurements were taken; it was renamed afterwards, its contents unchanged) |
| Date | 2026-12-07 |
| Duration | ~6 minutes |
| Rows | 8,063 data rows + header |
| Runs per measurement | 101, of which run 0 is the warm-up and is excluded from the statistics; 21 for RSA key generation |

## Caveats

- Other programs were running during this measurement, contrary to the
  project instruction to close them. This matches the conditions of
  environment 1, so the comparison between the two is not biased by it.
- Timing resolution is 100 ns (the granularity of `perf_counter_ns()` on
  Windows). 9 of the 83 measurement groups have an interquartile range of
  exactly 0 as a result — two more than environment 1, as expected on a faster
  machine, where the same tick covers a larger share of a short operation.

## Provenance note

`raw.csv` contains no record of the machine that produced it — the directory
name is the only label. This file exists so that the provenance survives if the
data is copied between machines. `bench_NV.py` was deliberately left
unmodified so that both runs come from identical code, as the project
instructions require.
