"""Isolated subprocess worker to measure wall-clock time and peak RSS accurately."""

import argparse
import json
import os
import sys
import time
from pathlib import Path
import psutil


def get_peak_rss_mib():
    """Return process peak RSS memory in MiB."""
    proc = psutil.Process(os.getpid())
    mem = proc.memory_info()
    if hasattr(mem, "peak_wset"):
        return mem.peak_wset / (1024 * 1024)
    try:
        import resource

        usage = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        if sys.platform == "darwin":
            return usage / (1024 * 1024)
        return usage / 1024.0
    except ImportError:
        return mem.rss / (1024 * 1024)


def main():
    parser = argparse.ArgumentParser(description="Run a single benchmark trial.")
    parser.add_argument("--engine", required=True)
    parser.add_argument("--task", required=True)
    parser.add_argument("--rows", type=int, required=True)
    parser.add_argument("--threads", type=int, default=4)
    parser.add_argument("--data-dir", required=True)
    args = parser.parse_args()

    thread_str = str(args.threads)
    os.environ["POLARS_MAX_THREADS"] = thread_str
    os.environ["OMP_NUM_THREADS"] = thread_str
    os.environ["OPENBLAS_NUM_THREADS"] = thread_str
    os.environ["MKL_NUM_THREADS"] = thread_str
    os.environ["NUMEXPR_MAX_THREADS"] = thread_str

    from workshop_template.benchmark.engines import (
        ENGINE_DISPATCH,
        canonical_hash,
        prepare_engine,
    )

    data_dir = Path(args.data_dir)
    orders_path = data_dir / f"orders_{args.rows}.parquet"
    customers_path = data_dir / "customers.parquet"

    prepare_engine(args.engine, args.threads)
    fn = ENGINE_DISPATCH[args.engine]
    start = time.perf_counter()
    table = fn(args.task, orders_path, customers_path, args.threads)
    elapsed = time.perf_counter() - start
    peak_rss_mib = get_peak_rss_mib()

    row_count, digest = canonical_hash(table)

    payload = {
        "engine": args.engine,
        "task": args.task,
        "rows": args.rows,
        "threads": args.threads,
        "wall_time_sec": round(elapsed, 6),
        "peak_rss_mib": round(peak_rss_mib, 2),
        "result_rows": row_count,
        "result_hash": digest,
    }
    print(json.dumps(payload))


if __name__ == "__main__":
    main()
