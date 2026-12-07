# Environment 1 — laptop

Measurement environment for `results/run-1/raw.csv`.

## Hardware

| | |
|---|---|
| Machine type | Laptop |
| CPU | AMD Ryzen 5 7520U, 2.80 GHz base |
| CPU identification | AMD64 Family 23 Model 160 — Zen 2 microarchitecture ("Mendocino"), 6 nm |
| Cores / threads | 4 cores / 8 logical processors |
| RAM | **TODO — read this on the laptop** |
| Power | Mains / battery: **TODO — record which was in use** |

The `7520U` model number belongs to AMD's 7000-series mobile naming, but the
silicon is Zen 2, not Zen 4: family 23 (0x17) model 160 (0xA0) is Mendocino.
This matters when comparing against environment 2, which is Zen 3.

## Software

| | |
|---|---|
| OS | Windows 11 Home, build 26300, x86-64 |
| Python | 3.11.9 |
| cryptography | 51.0.1 |
| OpenSSL backend | OpenSSL 4.1.1, 1 Dec 2026 |
| Install method | `pip install` into a project virtual environment (`.venv/`) |

## Run

| | |
|---|---|
| Command | `python bench_NV.py results/run-1` (the script was named `my_project.py` when these measurements were taken; it was renamed afterwards, its contents unchanged) |
| Date | 2026-12-07 (from the `raw.csv` file timestamp) |
| Rows | 8,063 data rows + header |
| Runs per measurement | 101, of which run 0 is the warm-up and is excluded from the statistics; 21 for RSA key generation |

## Caveats

- Other programs were running during this measurement, contrary to the
  project instruction to close them. The timings are low-variance and look
  clean, but this is a known deviation.
- Timing resolution is 100 ns (the granularity of `perf_counter_ns()` on
  Windows). 7 of the 83 measurement groups have an interquartile range of
  exactly 0 as a result; these are the short AEAD operations, where a single
  call spans only a handful of clock ticks.

## Provenance note

`raw.csv` contains no record of the machine that produced it — the directory
name is the only label. This file exists so that the provenance survives if the
data is copied between machines. `bench_NV.py` was deliberately left
unmodified so that both runs come from identical code, as the project
instructions require.
