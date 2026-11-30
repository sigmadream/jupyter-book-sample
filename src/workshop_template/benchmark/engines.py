"""Benchmark implementations for Pandas, Polars, DuckDB, and PyArrow."""

import hashlib
import os
import numpy as np
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

TASKS = [
    "filter",
    "groupby",
    "join",
    "string_norm",
    "time_agg",
    "window_sort",
]

ENGINES = ["pandas", "polars", "duckdb", "pyarrow"]


def canonical_hash(table):
    """Compute a deterministic SHA-256 hash and row count from an Arrow table."""
    hasher = hashlib.sha256()
    hasher.update(f"rows={table.num_rows};".encode("utf-8"))

    for field in table.schema:
        col = table[field.name].combine_chunks()
        hasher.update(f"col={field.name};".encode("utf-8"))

        if pa.types.is_integer(field.type):
            arr = col.cast(pa.int64()).to_numpy(zero_copy_only=False)
            hasher.update(arr.tobytes())
        elif pa.types.is_floating(field.type):
            arr = col.cast(pa.float64()).to_numpy(zero_copy_only=False)
            rounded = np.round(arr, 2) + 0.0
            hasher.update(rounded.tobytes())
        elif pa.types.is_string(field.type) or pa.types.is_large_string(field.type):
            str_col = col.cast(pa.string())
            for val in str_col.to_pylist():
                hasher.update(("" if val is None else val).encode("utf-8"))
                hasher.update(b"\x00")
        else:
            for val in col.to_pylist():
                hasher.update(str(val).encode("utf-8"))
                hasher.update(b"\x00")

    return table.num_rows, hasher.hexdigest()[:16]


def prepare_engine(engine, threads):
    """Import engine and apply thread limits before starting the benchmark timer."""
    thread_str = str(threads)
    os.environ["POLARS_MAX_THREADS"] = thread_str
    os.environ["OMP_NUM_THREADS"] = thread_str
    os.environ["OPENBLAS_NUM_THREADS"] = thread_str
    os.environ["MKL_NUM_THREADS"] = thread_str
    os.environ["NUMEXPR_MAX_THREADS"] = thread_str

    if engine == "pandas":
        import pandas  # noqa: F401
    elif engine == "polars":
        import polars  # noqa: F401
    elif engine == "duckdb":
        import duckdb  # noqa: F401
    elif engine == "pyarrow":
        import pyarrow.acero  # noqa: F401
        import pyarrow.dataset  # noqa: F401

        pa.set_cpu_count(int(threads))
        pa.set_io_thread_count(int(threads))
    else:
        raise ValueError(f"Unknown engine: {engine}")


def run_pandas(task, orders_path, customers_path, threads):
    """Run the requested benchmark task using Pandas."""
    import pandas as pd

    if task == "filter":
        df = pd.read_parquet(
            orders_path,
            columns=[
                "order_id",
                "customer_id",
                "category",
                "status",
                "amount",
                "quantity",
            ],
        )
        res = df[
            (df["status"] == "completed")
            & (df["amount"] >= 250.0)
            & (df["quantity"] >= 10)
        ][["order_id", "customer_id", "category", "amount", "quantity"]]
        res = res.sort_values(by=["amount", "order_id"], ascending=[False, True])
        return pa.Table.from_pandas(res, preserve_index=False)

    if task == "groupby":
        df = pd.read_parquet(
            orders_path, columns=["order_id", "category", "region", "amount"]
        )
        res = (
            df.groupby(["category", "region"], as_index=False)
            .agg(
                order_count=("order_id", "count"),
                total_amount=("amount", "sum"),
                avg_amount=("amount", "mean"),
            )
            .sort_values(by=["category", "region"], ascending=[True, True])
        )
        return pa.Table.from_pandas(res, preserve_index=False)

    if task == "join":
        orders = pd.read_parquet(
            orders_path, columns=["order_id", "customer_id", "region", "amount"]
        )
        customers = pd.read_parquet(
            customers_path, columns=["customer_id", "tier", "discount_rate"]
        )
        merged = orders.merge(customers, on="customer_id", how="inner")
        merged["net_amount"] = merged["amount"] * (1.0 - merged["discount_rate"])
        res = (
            merged.groupby(["tier", "region"], as_index=False)
            .agg(
                order_count=("order_id", "count"),
                net_revenue=("net_amount", "sum"),
            )
            .sort_values(by=["tier", "region"], ascending=[True, True])
        )
        return pa.Table.from_pandas(res, preserve_index=False)

    if task == "string_norm":
        df = pd.read_parquet(orders_path, columns=["order_id", "raw_code", "amount"])
        df["clean_code"] = (
            df["raw_code"].str.strip().str.lower().str.replace("_", "-", regex=False)
        )
        res = (
            df.groupby("clean_code", as_index=False)
            .agg(
                order_count=("order_id", "count"),
                total_amount=("amount", "sum"),
            )
            .sort_values(by=["clean_code"], ascending=[True])
        )
        return pa.Table.from_pandas(res, preserve_index=False)

    if task == "time_agg":
        df = pd.read_parquet(orders_path, columns=["order_id", "order_ts", "amount"])
        df["order_hour"] = df["order_ts"].dt.hour
        res = (
            df.groupby("order_hour", as_index=False)
            .agg(
                order_count=("order_id", "count"),
                total_amount=("amount", "sum"),
            )
            .sort_values(by=["order_hour"], ascending=[True])
        )
        return pa.Table.from_pandas(res, preserve_index=False)

    if task == "window_sort":
        df = pd.read_parquet(
            orders_path, columns=["order_id", "category", "status", "amount"]
        )
        df = df[df["status"] == "completed"].copy()
        cat_avg = df.groupby("category")["amount"].transform("mean")
        df["diff_from_avg"] = df["amount"] - cat_avg
        res = (
            df[["order_id", "category", "amount", "diff_from_avg"]]
            .sort_values(by=["diff_from_avg", "order_id"], ascending=[False, True])
            .head(500)
        )
        return pa.Table.from_pandas(res, preserve_index=False)

    raise ValueError(f"Unknown task: {task}")


def run_polars(task, orders_path, customers_path, threads):
    """Run the requested benchmark task using Polars lazy API."""
    os.environ["POLARS_MAX_THREADS"] = str(threads)
    import polars as pl

    if task == "filter":
        q = (
            pl.scan_parquet(orders_path)
            .filter(
                (pl.col("status") == "completed")
                & (pl.col("amount") >= 250.0)
                & (pl.col("quantity") >= 10)
            )
            .select(["order_id", "customer_id", "category", "amount", "quantity"])
            .sort(["amount", "order_id"], descending=[True, False])
        )
        return q.collect().to_arrow()

    if task == "groupby":
        q = (
            pl.scan_parquet(orders_path)
            .group_by(["category", "region"])
            .agg(
                pl.col("order_id").count().alias("order_count"),
                pl.col("amount").sum().alias("total_amount"),
                pl.col("amount").mean().alias("avg_amount"),
            )
            .sort(["category", "region"])
        )
        return q.collect().to_arrow()

    if task == "join":
        orders = pl.scan_parquet(orders_path)
        customers = pl.scan_parquet(customers_path)
        q = (
            orders.join(customers, on="customer_id", how="inner")
            .with_columns(
                (pl.col("amount") * (1.0 - pl.col("discount_rate"))).alias("net_amount")
            )
            .group_by(["tier", "region"])
            .agg(
                pl.col("order_id").count().alias("order_count"),
                pl.col("net_amount").sum().alias("net_revenue"),
            )
            .sort(["tier", "region"])
        )
        return q.collect().to_arrow()

    if task == "string_norm":
        q = (
            pl.scan_parquet(orders_path)
            .with_columns(
                pl.col("raw_code")
                .str.strip_chars()
                .str.to_lowercase()
                .str.replace_all("_", "-", literal=True)
                .alias("clean_code")
            )
            .group_by("clean_code")
            .agg(
                pl.col("order_id").count().alias("order_count"),
                pl.col("amount").sum().alias("total_amount"),
            )
            .sort("clean_code")
        )
        return q.collect().to_arrow()

    if task == "time_agg":
        q = (
            pl.scan_parquet(orders_path)
            .with_columns(pl.col("order_ts").dt.hour().alias("order_hour"))
            .group_by("order_hour")
            .agg(
                pl.col("order_id").count().alias("order_count"),
                pl.col("amount").sum().alias("total_amount"),
            )
            .sort("order_hour")
        )
        return q.collect().to_arrow()

    if task == "window_sort":
        q = (
            pl.scan_parquet(orders_path)
            .filter(pl.col("status") == "completed")
            .with_columns(
                (pl.col("amount") - pl.col("amount").mean().over("category")).alias(
                    "diff_from_avg"
                )
            )
            .select(["order_id", "category", "amount", "diff_from_avg"])
            .sort(["diff_from_avg", "order_id"], descending=[True, False])
            .head(500)
        )
        return q.collect().to_arrow()

    raise ValueError(f"Unknown task: {task}")


def run_duckdb(task, orders_path, customers_path, threads):
    """Run the requested benchmark task using DuckDB SQL."""
    import duckdb

    con = duckdb.connect()
    con.execute(f"SET threads = {int(threads)}")
    orders_sql = f"read_parquet('{str(orders_path).replace(chr(92), '/')}')"
    customers_sql = f"read_parquet('{str(customers_path).replace(chr(92), '/')}')"

    if task == "filter":
        sql = f"""
            SELECT order_id, customer_id, category, amount, quantity
            FROM {orders_sql}
            WHERE status = 'completed' AND amount >= 250.0 AND quantity >= 10
            ORDER BY amount DESC, order_id ASC
        """
    elif task == "groupby":
        sql = f"""
            SELECT
                category,
                region,
                COUNT(order_id) AS order_count,
                SUM(amount) AS total_amount,
                AVG(amount) AS avg_amount
            FROM {orders_sql}
            GROUP BY category, region
            ORDER BY category ASC, region ASC
        """
    elif task == "join":
        sql = f"""
            SELECT
                c.tier,
                o.region,
                COUNT(o.order_id) AS order_count,
                SUM(o.amount * (1.0 - c.discount_rate)) AS net_revenue
            FROM {orders_sql} o
            INNER JOIN {customers_sql} c ON o.customer_id = c.customer_id
            GROUP BY c.tier, o.region
            ORDER BY c.tier ASC, o.region ASC
        """
    elif task == "string_norm":
        sql = f"""
            SELECT
                REPLACE(LOWER(TRIM(raw_code)), '_', '-') AS clean_code,
                COUNT(order_id) AS order_count,
                SUM(amount) AS total_amount
            FROM {orders_sql}
            GROUP BY clean_code
            ORDER BY clean_code ASC
        """
    elif task == "time_agg":
        sql = f"""
            SELECT
                EXTRACT(HOUR FROM order_ts) AS order_hour,
                COUNT(order_id) AS order_count,
                SUM(amount) AS total_amount
            FROM {orders_sql}
            GROUP BY order_hour
            ORDER BY order_hour ASC
        """
    elif task == "window_sort":
        sql = f"""
            SELECT
                order_id,
                category,
                amount,
                amount - AVG(amount) OVER (PARTITION BY category) AS diff_from_avg
            FROM {orders_sql}
            WHERE status = 'completed'
            ORDER BY diff_from_avg DESC, order_id ASC
            LIMIT 500
        """
    else:
        con.close()
        raise ValueError(f"Unknown task: {task}")

    result = con.sql(sql).to_arrow_table()
    con.close()
    return result


def run_pyarrow(task, orders_path, customers_path, threads):
    """Run the requested benchmark task using PyArrow and pyarrow.compute."""
    pa.set_cpu_count(int(threads))
    pa.set_io_thread_count(int(threads))

    if task == "filter":
        table = pq.read_table(
            orders_path,
            columns=[
                "order_id",
                "customer_id",
                "category",
                "status",
                "amount",
                "quantity",
            ],
            filters=[
                ("status", "==", "completed"),
                ("amount", ">=", 250.0),
                ("quantity", ">=", 10),
            ],
        )
        res = table.select(
            ["order_id", "customer_id", "category", "amount", "quantity"]
        )
        return res.sort_by([("amount", "descending"), ("order_id", "ascending")])

    if task == "groupby":
        table = pq.read_table(
            orders_path, columns=["order_id", "category", "region", "amount"]
        )
        grouped = table.group_by(["category", "region"]).aggregate(
            [
                ("order_id", "count"),
                ("amount", "sum"),
                ("amount", "mean"),
            ]
        )
        grouped = grouped.rename_columns(
            ["category", "region", "order_count", "total_amount", "avg_amount"]
        )
        return grouped.sort_by([("category", "ascending"), ("region", "ascending")])

    if task == "join":
        orders = pq.read_table(
            orders_path, columns=["order_id", "customer_id", "region", "amount"]
        )
        customers = pq.read_table(
            customers_path, columns=["customer_id", "tier", "discount_rate"]
        )
        joined = orders.join(customers, keys="customer_id", join_type="inner")
        net_amount = pc.multiply(
            joined["amount"], pc.subtract(1.0, joined["discount_rate"])
        )
        joined = joined.append_column("net_amount", net_amount)
        grouped = joined.group_by(["tier", "region"]).aggregate(
            [
                ("order_id", "count"),
                ("net_amount", "sum"),
            ]
        )
        grouped = grouped.rename_columns(
            ["tier", "region", "order_count", "net_revenue"]
        )
        return grouped.sort_by([("tier", "ascending"), ("region", "ascending")])

    if task == "string_norm":
        table = pq.read_table(orders_path, columns=["order_id", "raw_code", "amount"])
        stripped = pc.utf8_trim_whitespace(table["raw_code"])
        lowered = pc.utf8_lower(stripped)
        cleaned = pc.replace_substring(lowered, pattern="_", replacement="-")
        table = table.append_column("clean_code", cleaned)
        grouped = table.group_by("clean_code").aggregate(
            [
                ("order_id", "count"),
                ("amount", "sum"),
            ]
        )
        grouped = grouped.rename_columns(["clean_code", "order_count", "total_amount"])
        return grouped.sort_by([("clean_code", "ascending")])

    if task == "time_agg":
        table = pq.read_table(orders_path, columns=["order_id", "order_ts", "amount"])
        hours = pc.hour(table["order_ts"])
        table = table.append_column("order_hour", hours)
        grouped = table.group_by("order_hour").aggregate(
            [
                ("order_id", "count"),
                ("amount", "sum"),
            ]
        )
        grouped = grouped.rename_columns(["order_hour", "order_count", "total_amount"])
        return grouped.sort_by([("order_hour", "ascending")])

    if task == "window_sort":
        table = pq.read_table(
            orders_path,
            columns=["order_id", "category", "status", "amount"],
            filters=[("status", "==", "completed")],
        )
        cat_stats = table.group_by("category").aggregate([("amount", "mean")])
        joined = table.join(cat_stats, keys="category", join_type="inner")
        diff = pc.subtract(joined["amount"], joined["amount_mean"])
        joined = joined.append_column("diff_from_avg", diff)
        selected = joined.select(["order_id", "category", "amount", "diff_from_avg"])
        sorted_tbl = selected.sort_by(
            [("diff_from_avg", "descending"), ("order_id", "ascending")]
        )
        return sorted_tbl.slice(0, 500)

    raise ValueError(f"Unknown task: {task}")


ENGINE_DISPATCH = {
    "pandas": run_pandas,
    "polars": run_polars,
    "duckdb": run_duckdb,
    "pyarrow": run_pyarrow,
}
