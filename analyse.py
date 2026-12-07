"""Build the report tables and plots for one CryptoBench run.

Usage: python analyse.py results/run-1 [--label "Usual machine"]

Reads raw.csv and writes tables.md, tables.csv and three PNG plots into the
same directory. Run 0 of every measurement is the warm-up and is left out of
the statistics; quartiles come from statistics.quantiles with n=4, as the
project specification requires.
"""

import argparse
import csv
import statistics
from collections import defaultdict
from math import floor, log10
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

# algorithm order follows Tables 1 to 3 of the specification
KEM = ["RSA-OAEP-3072", "RSA-OAEP-7680", "ECDH-P-256", "ECDH-P-384",
       "ECDH-P-521", "X25519", "ML-KEM-768", "ML-KEM-1024"]
SIG = ["RSA-PSS-3072", "RSA-PSS-7680", "ECDSA-P-256", "ECDSA-P-384",
       "ECDSA-P-521", "Ed25519", "ML-DSA-44", "ML-DSA-65", "ML-DSA-87"]
AEAD = ["AES-128-GCM", "AES-256-GCM", "ChaCha20-Poly1305", "AES-256-GCM-SIV"]
LENGTHS = [64, 1024, 16384, 1048576]
LENGTH_LABELS = {64: "64 B", 1024: "1 KiB", 16384: "16 KiB", 1048576: "1 MiB"}

# categorical slots 1-4 of the validated light-mode palette
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600"]
MARKERS = ["o", "s", "^", "D"]
INK, INK_2, GRID, AXIS = "#191919", "#666666", "#e6e6e6", "#cccccc"

plt.rcParams.update({
    "font.size": 10, "text.color": INK, "axes.labelcolor": INK,
    "xtick.color": INK_2, "ytick.color": INK_2, "axes.edgecolor": AXIS,
    "figure.dpi": 200, "savefig.dpi": 200, "savefig.bbox": "tight",
})


def load(path):
    """Return {(part, algorithm, operation, message_bytes): [ns, ...]}, no warm-ups."""
    runs = defaultdict(list)
    with path.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            if int(row["run"]) == 0:
                continue
            key = (row["part"], row["algorithm"], row["operation"], int(row["message_bytes"]))
            runs[key].append(int(row["nanoseconds"]))
    return runs


def median_iqr_ms(nanoseconds):
    first, median, third = statistics.quantiles(nanoseconds, n=4)
    return median / 1e6, (third - first) / 1e6


def sig(value, digits=3):
    """Format to three significant figures without scientific notation."""
    if value == 0:
        return "0"
    places = digits - 1 - floor(log10(abs(value)))
    return f"{round(value, places):.{max(places, 0)}f}"


def stat_table(runs, part, algorithms, operations):
    """Rows of (algorithm, [(median, iqr), ...]) in specification order."""
    table = []
    for algorithm in algorithms:
        cells = [median_iqr_ms(runs[(part, algorithm, op, 0)]) for op in operations]
        table.append((algorithm, cells))
    return table


def aead_table(runs):
    table = []
    for algorithm in AEAD:
        for length in LENGTHS:
            cells = [median_iqr_ms(runs[("aead", algorithm, op, length)])
                     for op in ("encrypt", "decrypt")]
            table.append((f"{algorithm} / {LENGTH_LABELS[length]}", cells))
    return table


def write_tables(out_dir, label, parts):
    """parts: [(heading, first_column, operations, rows)]"""
    with (out_dir / "tables.md").open("w", encoding="utf-8") as md, \
         (out_dir / "tables.csv").open("w", newline="", encoding="utf-8") as fh:
        out = csv.writer(fh)
        md.write(f"# CryptoBench results - {label}\n\nAll times in milliseconds "
                 "(median and interquartile range of 100 runs, 20 for RSA key "
                 "generation; the warm-up run is excluded).\n")
        for heading, first, operations, rows in parts:
            md.write(f"\n## {heading}\n\n")
            md.write(f"| {first} | " + " | ".join(
                f"{op} median | {op} IQR" for op in operations) + " |\n")
            md.write("|" + "---|" * (1 + 2 * len(operations)) + "\n")
            out.writerow([heading])
            out.writerow([first] + [h for op in operations
                                    for h in (f"{op} median (ms)", f"{op} IQR (ms)")])
            for name, cells in rows:
                flat = [sig(v) for cell in cells for v in cell]
                md.write(f"| {name} | " + " | ".join(flat) + " |\n")
                out.writerow([name] + flat)
            out.writerow([])


def bar_plot(path, title, rows, operations):
    """Grouped bars of the median time, logarithmic time axis."""
    fig, ax = plt.subplots(figsize=(9.5, 4.6))
    names = [name for name, _ in rows]
    positions = range(len(names))
    group = 0.82
    width = group / len(operations) * 0.92        # the 8 % left over is the gap

    lowest = min(cell[0] for _, cells in rows for cell in cells)
    highest = max(cell[0] for _, cells in rows for cell in cells)
    floor_ms = 10 ** floor(log10(lowest))

    ax.set_axisbelow(True)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    for index, operation in enumerate(operations):
        offset = -group / 2 + group / len(operations) * (index + 0.5)
        # bars are drawn from the axis floor up to the median, so that on the
        # logarithmic axis the top of each bar sits exactly at its median
        ax.bar([p + offset for p in positions],
               [cells[index][0] - floor_ms for _, cells in rows],
               width=width, bottom=floor_ms, color=SERIES[index], label=operation,
               linewidth=0)

    ax.set_yscale("log")
    ax.set_ylim(floor_ms, highest * 3)
    ax.set_ylabel("Median time (ms, log scale)")
    ax.set_xticks(list(positions), names, rotation=30, ha="right")
    ax.set_title(title, color=INK, loc="left", pad=12)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: sig(v, 2)))
    ax.legend(frameon=False, ncols=len(operations), loc="upper left",
              bbox_to_anchor=(0, 1.02), labelcolor=INK)
    fig.savefig(path)
    plt.close(fig)


def aead_plot(path, title, runs):
    """Median encryption time against message length, both axes logarithmic."""
    fig, ax = plt.subplots(figsize=(8.2, 4.8))
    ax.set_axisbelow(True)
    ax.grid(color=GRID, linewidth=0.8)
    ends = []
    for index, algorithm in enumerate(AEAD):
        medians = [median_iqr_ms(runs[("aead", algorithm, "encrypt", n)])[0]
                   for n in LENGTHS]
        ax.plot(LENGTHS, medians, color=SERIES[index], marker=MARKERS[index],
                markersize=5.5, linewidth=2, label=algorithm)
        ends.append((medians[-1], algorithm))

    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Message length (bytes, log scale)")
    ax.set_ylabel("Median encryption time (ms, log scale)")
    ax.set_xticks(LENGTHS, [LENGTH_LABELS[n] for n in LENGTHS])
    ax.set_xlim(40, 4.5e6)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: sig(v, 2)))
    ax.set_title(title, color=INK, loc="left", pad=12)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.legend(frameon=False, loc="upper left", labelcolor=INK)

    # direct labels at the right end, so identity is never colour alone; lines
    # whose medians nearly coincide get their labels pushed apart
    fig.canvas.draw()
    low, high = ax.get_ylim()
    decades = log10(high) - log10(low)
    height_points = ax.get_window_extent().height * 72 / fig.dpi
    gap = 10.5 * decades / height_points            # 10.5 pt, in decades
    placed = []
    for median, algorithm in sorted(ends):
        y = log10(median)
        if placed and y - placed[-1][0] < gap:
            y = placed[-1][0] + gap
        placed.append((y, median, algorithm))
    for y, median, algorithm in placed:
        ax.annotate(algorithm, (LENGTHS[-1], 10 ** y), textcoords="offset points",
                    xytext=(9, 0), va="center", fontsize=8.5, color=INK_2,
                    annotation_clip=False)
    fig.savefig(path)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description="Build the CryptoBench tables and plots.")
    parser.add_argument("run_dir", type=Path, help="directory holding raw.csv")
    parser.add_argument("--label", default=None, help="name of the environment")
    args = parser.parse_args()
    label = args.label or args.run_dir.name

    runs = load(args.run_dir / "raw.csv")
    kem = stat_table(runs, "kem", KEM, ("keygen", "encapsulate", "decapsulate"))
    sigs = stat_table(runs, "signature", SIG, ("keygen", "sign", "verify"))

    write_tables(args.run_dir, label, [
        ("Part 2: Key establishment", "Algorithm",
         ("keygen", "encapsulate", "decapsulate"), kem),
        ("Part 3: Digital signatures", "Algorithm", ("keygen", "sign", "verify"), sigs),
        ("Part 4: Authenticated encryption", "Algorithm / message length",
         ("encrypt", "decrypt"), aead_table(runs)),
    ])

    bar_plot(args.run_dir / "part2_kem.png",
             f"Key establishment - median operation time ({label})",
             kem, ("keygen", "encapsulate", "decapsulate"))
    bar_plot(args.run_dir / "part3_signatures.png",
             f"Digital signatures - median operation time ({label})",
             sigs, ("keygen", "sign", "verify"))
    aead_plot(args.run_dir / "part4_aead.png",
              f"Authenticated encryption - median encryption time ({label})", runs)

    print(f"Wrote tables.md, tables.csv and three plots to {args.run_dir}")


if __name__ == "__main__":
    main()
