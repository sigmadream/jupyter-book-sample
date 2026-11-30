"""Orchestrator for running the reproducible DataFrame engine benchmark."""

import argparse
import csv
import json
import os
import platform
import statistics
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
import psutil

from workshop_template.benchmark.data_gen import DEFAULT_SIZES, ensure_datasets
from workshop_template.benchmark.engines import ENGINES, TASKS


def collect_environment(threads):
    """Collect hardware, OS, Python, and library versions for reproducibility."""
    import duckdb
    import numpy
    import pandas
    import polars
    import pyarrow

    return {
        "timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "python_version": platform.python_version(),
        "os": f"{platform.system()} {platform.release()}",
        "machine": platform.machine(),
        "cpu_physical": psutil.cpu_count(logical=False),
        "cpu_logical": psutil.cpu_count(logical=True),
        "ram_total_gib": round(psutil.virtual_memory().total / (1024**3), 2),
        "threads": threads,
        "versions": {
            "pandas": pandas.__version__,
            "polars": polars.__version__,
            "duckdb": duckdb.__version__,
            "pyarrow": pyarrow.__version__,
            "numpy": numpy.__version__,
        },
    }


def run_trial(engine, task, rows, threads, data_dir):
    """Execute one isolated subprocess trial and parse its JSON result."""
    cmd = [
        sys.executable,
        "-m",
        "workshop_template.benchmark.worker",
        "--engine",
        engine,
        "--task",
        task,
        "--rows",
        str(rows),
        "--threads",
        str(threads),
        "--data-dir",
        str(data_dir),
    ]
    env = os.environ.copy()
    env["POLARS_MAX_THREADS"] = str(threads)
    env["OMP_NUM_THREADS"] = str(threads)
    env["OPENBLAS_NUM_THREADS"] = str(threads)
    env["MKL_NUM_THREADS"] = str(threads)
    env["NUMEXPR_MAX_THREADS"] = str(threads)

    proc = subprocess.run(cmd, capture_output=True, text=True, env=env, check=True)
    lines = [line.strip() for line in proc.stdout.splitlines() if line.strip()]
    return json.loads(lines[-1])


def run_benchmark(data_dir, output_dir, sizes=None, threads=4, repeats=3):
    """Run all benchmark combinations, verify hashes, and persist results."""
    if sizes is None:
        sizes = DEFAULT_SIZES

    data_path = Path(data_dir)
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    print("Generating Parquet datasets...")
    customers_path, order_paths = ensure_datasets(data_path, sizes=sizes)
    dataset_sizes_mb = {
        "customers": round(customers_path.stat().st_size / (1024 * 1024), 2)
    }
    for n_rows, p in order_paths.items():
        dataset_sizes_mb[str(n_rows)] = round(p.stat().st_size / (1024 * 1024), 2)

    env_meta = collect_environment(threads)
    env_meta["dataset_parquet_mb"] = dataset_sizes_mb

    records = []
    verification = []

    for n_rows in sizes:
        n_rep = 1 if n_rows >= 10_000_000 and repeats > 2 else repeats
        if n_rows >= 10_000_000:
            n_rep = min(repeats, 2)
        for task in TASKS:
            task_hashes = {}
            task_counts = {}
            for engine in ENGINES:
                times = []
                peaks = []
                last_trial = None
                for _ in range(n_rep):
                    trial = run_trial(engine, task, n_rows, threads, data_path)
                    times.append(trial["wall_time_sec"])
                    peaks.append(trial["peak_rss_mib"])
                    last_trial = trial

                med_time = round(statistics.median(times), 6)
                med_rss = round(statistics.median(peaks), 2)
                rec = {
                    "rows": n_rows,
                    "task": task,
                    "engine": engine,
                    "threads": threads,
                    "repeats": n_rep,
                    "wall_time_sec": med_time,
                    "peak_rss_mib": med_rss,
                    "result_rows": last_trial["result_rows"],
                    "result_hash": last_trial["result_hash"],
                }
                records.append(rec)
                task_hashes[engine] = last_trial["result_hash"]
                task_counts[engine] = last_trial["result_rows"]
                print(
                    f"[rows={n_rows:>10,} | {task:<11} | {engine:<7}] "
                    f"time={med_time:.4f}s | peak_rss={med_rss:>7.1f} MiB | "
                    f"out_rows={last_trial['result_rows']:>9,} | hash={last_trial['result_hash']}"
                )

            all_match = (
                len(set(task_hashes.values())) == 1
                and len(set(task_counts.values())) == 1
            )
            verification.append(
                {
                    "rows": n_rows,
                    "task": task,
                    "matched": all_match,
                    "result_rows": next(iter(task_counts.values())),
                    "result_hash": next(iter(task_hashes.values())),
                    "hashes_by_engine": task_hashes,
                }
            )
            if not all_match:
                print(
                    f"WARNING: Hash mismatch for rows={n_rows}, task={task}: {task_hashes}"
                )

    payload = {
        "environment": env_meta,
        "verification": verification,
        "results": records,
    }

    json_path = out_path / "benchmark_results.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)

    csv_path = out_path / "benchmark_results.csv"
    fieldnames = [
        "rows",
        "task",
        "engine",
        "threads",
        "repeats",
        "wall_time_sec",
        "peak_rss_mib",
        "result_rows",
        "result_hash",
    ]
    with open(csv_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(records)

    print(f"Saved JSON results to {json_path}")
    print(f"Saved CSV results to {csv_path}")
    return payload


def main():
    parser = argparse.ArgumentParser(
        description="Run Pandas/Polars/DuckDB/PyArrow benchmark suite."
    )
    parser.add_argument("--data-dir", default="data/benchmark")
    parser.add_argument("--output-dir", default="content/data")
    parser.add_argument("--threads", type=int, default=4)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument(
        "--sizes",
        type=int,
        nargs="+",
        default=DEFAULT_SIZES,
    )
    args = parser.parse_args()
    run_benchmark(
        data_dir=args.data_dir,
        output_dir=args.output_dir,
        sizes=args.sizes,
        threads=args.threads,
        repeats=args.repeats,
    )


if __name__ == "__main__":
    main()
