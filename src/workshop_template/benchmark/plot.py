"""Generate publication-quality matplotlib figures from benchmark results."""

import argparse
import json
from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np

ENGINE_ORDER = ["pandas", "polars", "duckdb", "pyarrow"]
ENGINE_LABELS = {
    "pandas": "Pandas",
    "polars": "Polars",
    "duckdb": "DuckDB",
    "pyarrow": "PyArrow",
}
ENGINE_COLORS = {
    "pandas": "#E76F51",
    "polars": "#2A9D8F",
    "duckdb": "#E9C46A",
    "pyarrow": "#264653",
}
ENGINE_MARKERS = {
    "pandas": "o",
    "polars": "s",
    "duckdb": "^",
    "pyarrow": "D",
}
TASK_LABELS = {
    "filter": "Condition Filter & Sort",
    "groupby": "GroupBy Aggregation",
    "join": "Two-Table Join & Agg",
    "string_norm": "String Normalization",
    "time_agg": "Hourly Time Aggregation",
    "window_sort": "Window & Top-K Sort",
}


def load_results(json_path):
    with open(json_path, "r", encoding="utf-8") as f:
        return json.load(f)


def format_row_label(n_rows):
    if n_rows >= 1_000_000:
        return f"{n_rows // 1_000_000}M"
    if n_rows >= 1_000:
        return f"{n_rows // 1_000}K"
    return str(n_rows)


def plot_wall_time_scaling(data, fig_dir):
    """Plot 2x3 log-log wall-clock time scaling across all 6 tasks."""
    results = data["results"]
    tasks = list(TASK_LABELS.keys())
    sizes = sorted({r["rows"] for r in results})
    tick_labels = [format_row_label(s) for s in sizes]
    min_label = tick_labels[0]
    max_label = tick_labels[-1]

    fig, axes = plt.subplots(2, 3, figsize=(14, 8), sharex=True)
    axes_flat = axes.flatten()

    for ax, task in zip(axes_flat, tasks):
        for engine in ENGINE_ORDER:
            ys = [
                next(
                    r["wall_time_sec"]
                    for r in results
                    if r["rows"] == s and r["task"] == task and r["engine"] == engine
                )
                for s in sizes
            ]
            ax.plot(
                sizes,
                ys,
                label=ENGINE_LABELS[engine],
                color=ENGINE_COLORS[engine],
                marker=ENGINE_MARKERS[engine],
                linewidth=2.0,
                markersize=6,
            )
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_title(TASK_LABELS[task], fontsize=11, pad=8)
        ax.grid(True, which="both", linestyle="--", alpha=0.35)
        ax.set_xticks(sizes)
        ax.set_xticklabels(tick_labels)

    for ax in axes[:, 0]:
        ax.set_ylabel("Wall-clock Time (sec, log scale)")
    for ax in axes[1, :]:
        ax.set_xlabel("Dataset Size (rows)")

    handles, labels = axes_flat[0].get_legend_handles_labels()
    fig.legend(
        handles,
        labels,
        loc="upper center",
        ncol=4,
        frameon=False,
        fontsize=11,
        bbox_to_anchor=(0.5, 0.99),
    )
    fig.suptitle(
        f"Wall-Clock Execution Time Scaling ({min_label} to {max_label} Rows, 4 Threads)",
        fontsize=13,
        y=1.03,
    )
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    out_path = Path(fig_dir) / "benchmark_wall_time.png"
    fig.savefig(out_path, dpi=180, bbox_inches="tight")
    plt.close(fig)
    return out_path


def plot_peak_rss(data, fig_dir):
    """Plot peak RSS memory at 1M and 10M rows across tasks and engines."""
    results = data["results"]
    tasks = list(TASK_LABELS.keys())
    max_rows = max(r["rows"] for r in results)

    fig, ax = plt.subplots(figsize=(12, 5.5))
    x = np.arange(len(tasks))
    width = 0.2

    max_val = max(r["peak_rss_mib"] for r in results if r["rows"] == max_rows)
    for idx, engine in enumerate(ENGINE_ORDER):
        vals = [
            next(
                r["peak_rss_mib"]
                for r in results
                if r["rows"] == max_rows and r["task"] == t and r["engine"] == engine
            )
            for t in tasks
        ]
        offset = (idx - 1.5) * width
        bars = ax.bar(
            x + offset,
            vals,
            width,
            label=ENGINE_LABELS[engine],
            color=ENGINE_COLORS[engine],
            edgecolor="white",
            linewidth=0.6,
        )
        for bar, val in zip(bars, vals):
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                val + max_val * 0.015,
                f"{val:.0f}",
                ha="center",
                va="bottom",
                fontsize=8,
            )

    ax.set_xticks(x)
    ax.set_xticklabels([TASK_LABELS[t] for t in tasks], rotation=15, ha="right")
    ax.set_ylabel("Peak RSS Memory (MiB)")
    ax.set_ylim(
        0, max(r["peak_rss_mib"] for r in results if r["rows"] == max_rows) * 1.15
    )
    ax.set_title(
        f"Peak RSS Memory Comparison at {max_rows:,} Rows (Isolated Subprocess)",
        fontsize=13,
        pad=28,
    )
    ax.grid(True, axis="y", linestyle="--", alpha=0.35)
    ax.legend(
        frameon=False,
        ncol=4,
        loc="upper center",
        bbox_to_anchor=(0.5, 1.08),
    )
    fig.tight_layout()
    out_path = Path(fig_dir) / "benchmark_peak_rss.png"
    fig.savefig(out_path, dpi=180, bbox_inches="tight")
    plt.close(fig)
    return out_path


def plot_speedup(data, fig_dir):
    """Plot relative speedup vs Pandas at the largest dataset size."""
    results = data["results"]
    tasks = list(TASK_LABELS.keys())
    max_rows = max(r["rows"] for r in results)

    fig, ax = plt.subplots(figsize=(11, 5.5))
    y = np.arange(len(tasks))
    height = 0.25
    engines_fast = ["polars", "duckdb", "pyarrow"]

    all_speedups = []
    engine_speedups = {}
    for engine in engines_fast:
        speedups = []
        for task in tasks:
            pd_t = next(
                r["wall_time_sec"]
                for r in results
                if r["rows"] == max_rows
                and r["task"] == task
                and r["engine"] == "pandas"
            )
            eng_t = next(
                r["wall_time_sec"]
                for r in results
                if r["rows"] == max_rows and r["task"] == task and r["engine"] == engine
            )
            sp_val = pd_t / eng_t if eng_t > 0 else 0.0
            speedups.append(sp_val)
            all_speedups.append(sp_val)
        engine_speedups[engine] = speedups

    max_sp = max(all_speedups) if all_speedups else 1.0
    for idx, engine in enumerate(engines_fast):
        speedups = engine_speedups[engine]
        offset = (idx - 1) * height
        bars = ax.barh(
            y + offset,
            speedups,
            height,
            label=ENGINE_LABELS[engine],
            color=ENGINE_COLORS[engine],
        )
        for bar, sp in zip(bars, speedups):
            ax.text(
                sp + max_sp * 0.015,
                bar.get_y() + bar.get_height() / 2,
                f"{sp:.1f}x",
                va="center",
                ha="left",
                fontsize=8.5,
            )

    ax.axvline(
        1.0, color="#E76F51", linestyle="--", linewidth=1.2, label="Pandas (1.0x)"
    )
    ax.set_yticks(y)
    ax.set_yticklabels([TASK_LABELS[t] for t in tasks])
    ax.invert_yaxis()
    ax.set_xlim(0, max_sp * 1.15)
    ax.set_xlabel("Relative Speedup vs. Pandas (higher is faster)")
    ax.set_title(
        f"Relative Speedup Over Pandas at {max_rows:,} Rows (4 Threads)",
        fontsize=13,
        pad=28,
    )
    ax.grid(True, axis="x", linestyle="--", alpha=0.35)
    ax.legend(
        frameon=False,
        ncol=4,
        loc="upper center",
        bbox_to_anchor=(0.5, 1.08),
    )
    fig.tight_layout()
    out_path = Path(fig_dir) / "benchmark_speedup.png"
    fig.savefig(out_path, dpi=180, bbox_inches="tight")
    plt.close(fig)
    return out_path


def generate_all_plots(json_path, fig_dir):
    Path(fig_dir).mkdir(parents=True, exist_ok=True)
    data = load_results(json_path)
    p1 = plot_wall_time_scaling(data, fig_dir)
    p2 = plot_peak_rss(data, fig_dir)
    p3 = plot_speedup(data, fig_dir)
    print(f"Generated figures: {p1}, {p2}, {p3}")


def main():
    parser = argparse.ArgumentParser(description="Generate benchmark plots.")
    parser.add_argument("--input", default="content/data/benchmark_results.json")
    parser.add_argument("--fig-dir", default="content/figures")
    args = parser.parse_args()
    generate_all_plots(args.input, args.fig_dir)


if __name__ == "__main__":
    main()
