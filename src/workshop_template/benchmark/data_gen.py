"""Deterministic synthetic Parquet dataset generator for engine benchmarks."""

from pathlib import Path
import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq

CATEGORIES = ["electronics", "fashion", "grocery", "books", "home", "sports"]
REGIONS = ["seoul", "busan", "daegu", "incheon", "gwangju", "daejeon"]
STATUSES = ["completed", "pending", "cancelled", "refunded"]
RAW_CODES = [
    "  SKU-Alpha-01 ",
    " sku_beta_02  ",
    "SKU-Gamma-03",
    "  sku-DELTA-04",
    "Sku_Epsilon_05 ",
    "  SKU-Zeta-06  ",
    "sku-Eta-07 ",
    " SKU_Theta_08",
]
TIERS = ["bronze", "silver", "gold", "platinum"]

DEFAULT_SIZES = [10_000, 100_000, 1_000_000]
CUSTOMER_COUNT = 50_000


def generate_customers(data_dir, seed=42):
    """Generate the customers dimension table as a Parquet file."""
    path = Path(data_dir) / "customers.parquet"
    if path.exists():
        return path

    rng = np.random.default_rng(seed)
    customer_ids = np.arange(1, CUSTOMER_COUNT + 1, dtype=np.int64)
    tiers = np.array(TIERS)[rng.integers(0, len(TIERS), size=CUSTOMER_COUNT)]
    discount_rate = np.round(rng.uniform(0.0, 0.25, size=CUSTOMER_COUNT), 4)

    table = pa.table(
        {
            "customer_id": pa.array(customer_ids, type=pa.int64()),
            "tier": pa.array(tiers, type=pa.string()),
            "discount_rate": pa.array(discount_rate, type=pa.float64()),
        }
    )
    pq.write_table(table, path, compression="snappy")
    return path


def generate_orders(data_dir, n_rows, seed=42, chunk_size=1_000_000):
    """Generate the orders fact table with n_rows rows in chunks."""
    path = Path(data_dir) / f"orders_{n_rows}.parquet"
    if path.exists():
        return path

    rng = np.random.default_rng(seed + n_rows)
    base_ts = np.datetime64("2025-01-01T00:00:00", "s")
    seconds_in_year = 365 * 24 * 3600

    cat_arr = np.array(CATEGORIES)
    reg_arr = np.array(REGIONS)
    stat_arr = np.array(STATUSES)
    code_arr = np.array(RAW_CODES)

    schema = pa.schema(
        [
            ("order_id", pa.int64()),
            ("customer_id", pa.int64()),
            ("category", pa.string()),
            ("region", pa.string()),
            ("status", pa.string()),
            ("raw_code", pa.string()),
            ("quantity", pa.int32()),
            ("amount", pa.float64()),
            ("order_ts", pa.timestamp("s")),
        ]
    )

    writer = pq.ParquetWriter(path, schema, compression="snappy")
    try:
        offset = 0
        while offset < n_rows:
            size = min(chunk_size, n_rows - offset)
            order_ids = np.arange(offset + 1, offset + size + 1, dtype=np.int64)
            customer_ids = rng.integers(
                1, CUSTOMER_COUNT + 1, size=size, dtype=np.int64
            )
            categories = cat_arr[rng.integers(0, len(CATEGORIES), size=size)]
            regions = reg_arr[rng.integers(0, len(REGIONS), size=size)]
            statuses = stat_arr[
                rng.choice(len(STATUSES), size=size, p=[0.70, 0.15, 0.10, 0.05])
            ]
            raw_codes = code_arr[rng.integers(0, len(RAW_CODES), size=size)]
            quantities = rng.integers(1, 21, size=size, dtype=np.int32)
            amounts = np.round(rng.uniform(5.0, 500.0, size=size), 2)
            ts_offsets = rng.integers(0, seconds_in_year, size=size, dtype=np.int64)
            timestamps = base_ts + ts_offsets.astype("timedelta64[s]")

            batch = pa.table(
                {
                    "order_id": pa.array(order_ids, type=pa.int64()),
                    "customer_id": pa.array(customer_ids, type=pa.int64()),
                    "category": pa.array(categories, type=pa.string()),
                    "region": pa.array(regions, type=pa.string()),
                    "status": pa.array(statuses, type=pa.string()),
                    "raw_code": pa.array(raw_codes, type=pa.string()),
                    "quantity": pa.array(quantities, type=pa.int32()),
                    "amount": pa.array(amounts, type=pa.float64()),
                    "order_ts": pa.array(timestamps, type=pa.timestamp("s")),
                },
                schema=schema,
            )
            writer.write_table(batch)
            offset += size
    finally:
        writer.close()

    return path


def ensure_datasets(data_dir, sizes=None, seed=42):
    """Ensure customer and all sized order Parquet datasets exist."""
    data_path = Path(data_dir)
    data_path.mkdir(parents=True, exist_ok=True)
    if sizes is None:
        sizes = DEFAULT_SIZES

    customers_path = generate_customers(data_path, seed=seed)
    order_paths = {}
    for n_rows in sizes:
        order_paths[n_rows] = generate_orders(data_path, n_rows, seed=seed)
    return customers_path, order_paths
