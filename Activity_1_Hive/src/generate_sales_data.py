"""
Activity 1 - Dataset generator.

Creates the two CSV files consumed by the Hive sales analysis:
  * data/sales_data.csv    - one row per order (fact table)
  * data/customers_dim.csv - customer dimension table

Pure standard-library Python, deterministic (seed 42), macOS compatible.

    python3 src/generate_sales_data.py --orders 6000
"""

from __future__ import annotations

import argparse
import csv
import random
from datetime import date, timedelta
from pathlib import Path

ACTIVITY_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ACTIVITY_DIR / "data"

SEED = 42

REGIONS: dict[str, list[str]] = {
    "North": ["United States", "Canada"],
    "South": ["Brazil", "Argentina", "Mexico"],
    "East": ["Japan", "South Korea", "Australia"],
    "West": ["Germany", "France", "United Kingdom"],
    "Central": ["India", "United Arab Emirates", "South Africa"],
}

SEGMENTS = ["Consumer", "Corporate", "Small Business"]

CATALOGUE: dict[str, dict[str, float]] = {
    "Electronics": {
        "Wireless Headphones": 79.99,
        "Laptop Pro 14": 1299.00,
        "Smart Watch": 249.50,
        "4K Monitor": 429.00,
        "Mechanical Keyboard": 119.90,
    },
    "Furniture": {
        "Ergonomic Chair": 389.00,
        "Standing Desk": 549.00,
        "Bookshelf": 129.00,
        "Desk Lamp": 45.90,
    },
    "Office Supplies": {
        "Notebook Pack": 12.50,
        "Toner Cartridge": 89.99,
        "Stapler": 15.75,
        "Whiteboard": 74.20,
    },
    "Apparel": {
        "Running Shoes": 95.00,
        "Rain Jacket": 140.00,
        "Cotton T-Shirt": 24.99,
        "Backpack": 68.00,
    },
    "Grocery": {
        "Coffee Beans 1kg": 21.90,
        "Green Tea Pack": 9.80,
        "Olive Oil 750ml": 18.40,
    },
    "Sports": {
        "Yoga Mat": 39.95,
        "Dumbbell Set": 159.00,
        "Football": 29.50,
        "Tennis Racket": 110.00,
    },
}

PAYMENT_METHODS = ["Credit Card", "Debit Card", "PayPal", "Bank Transfer", "Cash on Delivery"]
CHANNELS = ["Online", "Retail Store", "Marketplace", "Wholesale"]


def build_customers(rng: random.Random, n: int = 450) -> list[dict]:
    """Customer dimension rows (one home region per customer)."""
    regions = list(REGIONS)
    rows = []
    signup_start = date(2022, 1, 1)
    for i in range(1, n + 1):
        region = regions[(i - 1) % len(regions)]
        rows.append(
            {
                "customer_id": f"C{i:04d}",
                "customer_name": f"Customer {i:04d}",
                "region": region,
                "segment": rng.choice(SEGMENTS),
                "signup_date": (
                    signup_start + timedelta(days=rng.randint(0, 900))
                ).isoformat(),
            }
        )
    return rows


def build_orders(rng: random.Random, customers: list[dict], n: int) -> list[dict]:
    """Fact rows: one per order, spread over calendar year 2025."""
    categories = list(CATALOGUE)
    start = date(2025, 1, 1)
    orders = []
    for order_id in range(1, n + 1):
        customer = rng.choice(customers)
        # 80 % of orders happen in the customer's home region
        if rng.random() < 0.8:
            region = customer["region"]
        else:
            region = rng.choice(list(REGIONS))
        country = rng.choice(REGIONS[region])
        category = rng.choices(categories, weights=[28, 14, 24, 16, 10, 8])[0]
        product, unit_price = rng.choice(list(CATALOGUE[category].items()))
        units = rng.choices([1, 2, 3, 4, 5, 6, 8, 10], weights=[35, 22, 15, 10, 7, 5, 4, 2])[0]
        order_date = start + timedelta(days=rng.randint(0, 364))
        orders.append(
            {
                "order_id": order_id,
                "order_date": order_date.isoformat(),
                "customer_id": customer["customer_id"],
                "region": region,
                "country": country,
                "category": category,
                "product": product,
                "units": units,
                "unit_price": f"{unit_price:.2f}",
                "total_amount": f"{units * unit_price:.2f}",
                "payment_method": rng.choices(
                    PAYMENT_METHODS, weights=[40, 22, 20, 12, 6]
                )[0],
                "channel": rng.choices(CHANNELS, weights=[52, 24, 16, 8])[0],
            }
        )
    return orders


def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Activity 1 sales dataset")
    parser.add_argument("--orders", type=int, default=6000, help="number of orders")
    parser.add_argument("--seed", type=int, default=SEED, help="random seed")
    args = parser.parse_args()

    rng = random.Random(args.seed)
    customers = build_customers(rng)
    orders = build_orders(rng, customers, args.orders)

    sales_path = DATA_DIR / "sales_data.csv"
    dim_path = DATA_DIR / "customers_dim.csv"
    write_csv(sales_path, orders)
    write_csv(dim_path, customers)

    revenue = sum(float(o["total_amount"]) for o in orders)
    print(f"[generate_sales_data] wrote {len(orders)} orders -> {sales_path}")
    print(f"[generate_sales_data] wrote {len(customers)} customers -> {dim_path}")
    print(f"[generate_sales_data] total revenue = {revenue:,.2f}")


if __name__ == "__main__":
    main()
