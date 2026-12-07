# CryptoBench

Running-time measurements of modern cryptographic algorithms — classical and
post-quantum — using Python's [`pyca/cryptography`](https://cryptography.io)
package, across three categories: key establishment, digital signatures and
authenticated encryption.

Measurements were taken in two environments and the report compares them.

## Layout

**`bench_NV.py` is the measurement script** — the file the project brief refers
to as `my_project.py`. It takes the output directory on its command line and
produces all of the data for one environment in a single run.

```
bench_NV.py                    measurement script; one run produces one raw.csv
analyse.py                     builds the tables and plots from a raw.csv
results/run-1/                 usual machine (laptop)
results/run-2/                 second environment (desktop PC)
    raw.csv                    one row per timed run, warm-ups included
    tables.md / tables.csv     medians and IQRs, computed from raw.csv
    part2_kem.png              plot: key establishment
    part3_signatures.png       plot: digital signatures
    part4_aead.png             plot: authenticated encryption
    environment.md             hardware, software and run details
```

## Requirements

Python **3.11.9** and the following packages, which are what both runs were
measured with. The measurement script needs only `cryptography` (the other two
are its dependencies); `matplotlib` and its dependencies are needed solely for
the plots and are not required to reproduce the raw data.

| Package | Version | Needed for |
|---|---|---|
| `cryptography` | 51.0.1 | measurement |
| `cffi` | 2.1.1 | measurement (dependency) |
| `pycparser` | 3.12 | measurement (dependency) |
| `matplotlib` | 3.11.2 | plots only |
| `contourpy` | 1.3.3 | plots only |
| `cycler` | 0.12.1 | plots only |
| `fonttools` | 4.69.1 | plots only |
| `kiwisolver` | 1.5.1 | plots only |
| `numpy` | 2.4.6 | plots only |
| `packaging` | 26.4 | plots only |
| `pillow` | 13.0.0 | plots only |
| `pyparsing` | 3.3.3 | plots only |
| `python-dateutil` | 4.0.0 | plots only |
| `tzdata` | 2026.6 | plots only |

`cryptography` 51.0.1 links against **OpenSSL 4.1.1**. Version 50 or later is
required, because ML-KEM and ML-DSA are not available before it.

## Reproducing the results

Install into a virtual environment rather than from the operating system's
package manager:

```
python -m venv .venv
.\.venv\Scripts\pip install cryptography==51.0.1 matplotlib==3.11.2
```

Measure. The directory is created if it does not exist, and the script refuses
to overwrite an existing `raw.csv`, so delete the old one to repeat a run:

```
.\.venv\Scripts\python bench_NV.py results/run-1
```

Build the tables and plots for that run:

```
.\.venv\Scripts\python analyse.py results/run-1 --label "Usual machine"
```

Everything in the report comes from these two commands. One run of
`bench_NV.py` produces all of the data for one environment: 8,063 timed
measurements across 83 algorithm/operation/message-length combinations.

## Method

- Each measurement runs **101 times**, or 21 times for RSA key generation.
- Run 0 is a **warm-up**: recorded in `raw.csv`, excluded from the statistics.
- Timing uses `time.perf_counter_ns()` read immediately before and after the
  call, with setup outside the timed region. The nonce for authenticated
  encryption is generated before the clock starts.
- Reported figures are the **median and interquartile range**, not the mean.
  Quartiles come from `statistics.quantiles(..., n=4)`; IQR = Q3 − Q1.
- Operations run one at a time in a single thread.

`raw.csv` has the header

```
part,algorithm,operation,message_bytes,run,nanoseconds
```

where `part` is `kem`, `signature` or `aead`; `message_bytes` is the message
length for authenticated encryption and 0 otherwise; and `run` counts from 0.

## The two environments

| | Laptop (usual machine) | Desktop PC (second environment) |
|---|---|---|
| Machine | Laptop | Desktop PC |
| CPU | AMD Ryzen 5 7520U (Zen 2), 4C/8T, 2.80 GHz | AMD Ryzen 7 5700X (Zen 3), 8C/16T, 3.40 GHz |
| Memory | 8 GB LPDDR5-5500 | 16 GB DDR4-3000, dual channel |
| OS | Windows 11 Home, build 26300 | Windows 11 Home, build 26300 |

Both run the same Python, `cryptography` and OpenSSL versions, and the same
unmodified `bench_NV.py`. Per-run details are in each `environment.md`.

## A note on the timer

The greatest common divisor of all 8,063 timings is 100 ns in both
environments — the resolution of `perf_counter_ns()` on Windows. The shortest
authenticated-encryption measurements (64 B and 1 KiB) span only a handful of
clock ticks, so some of their interquartile ranges are exactly 0. This is a
resolution limit, not an error in the data.
