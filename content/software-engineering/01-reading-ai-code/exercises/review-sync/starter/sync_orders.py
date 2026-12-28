"""Pull parts orders from the supplier into Spoke's database.

run() is started by cron every 15 minutes. The supplier also calls our webhook when a single
order changes. The web server checks the request's signature and passes the order to
handle_webhook().
"""

import logging
import sqlite3
from datetime import datetime

import httpx

log = logging.getLogger("spoke.sync")

PAGE_SIZE = 100
EPOCH = "1970-01-01T00:00:00+00:00"


def connect(db_path: str) -> sqlite3.Connection:
    db = sqlite3.connect(db_path)
    db.row_factory = sqlite3.Row
    return db


def load_cursor(db: sqlite3.Connection) -> str:
    row = db.execute("SELECT value FROM sync_state WHERE key = ?", ("orders",)).fetchone()
    return row["value"] if row else EPOCH


def save_cursor(db: sqlite3.Connection, value: str) -> None:
    db.execute(
        "INSERT INTO sync_state (key, value) VALUES (?, ?) "
        "ON CONFLICT (key) DO UPDATE SET value = excluded.value",
        ("orders", value),
    )
    db.commit()


def fetch_orders(client: httpx.Client, since: str) -> tuple[list[dict], str]:
    """The next orders changed after `since`, and the timestamp to continue from."""
    response = client.get("/orders", params={"updated_after": since, "limit": PAGE_SIZE})
    response.raise_for_status()
    orders = response.json()["orders"]
    return orders, orders[-1]["updated_at"] if orders else since


def find_shop_id(db: sqlite3.Connection, shop_code: str) -> int:
    row = db.execute(f"SELECT id FROM shops WHERE code = '{shop_code}'").fetchone()
    if row is None:
        raise ValueError(f"unknown shop {shop_code}")
    return row["id"]


def is_late(order: dict) -> bool:
    """True if the order should have shipped by now."""
    if order["status"] == "shipped":
        return False
    ship_by = datetime.fromisoformat(order["ship_by"]).replace(tzinfo=None)
    return ship_by < datetime.now()


def save_order(db: sqlite3.Connection, order: dict) -> None:
    shop_id = find_shop_id(db, order["shop_code"])
    values = (order["status"], order["total_cents"], is_late(order))
    existing = db.execute("SELECT id FROM orders WHERE ref = ?", (order["ref"],)).fetchone()
    if existing:
        db.execute(
            "UPDATE orders SET status = ?, total_cents = ?, late = ? WHERE id = ?",
            (*values, existing["id"]),
        )
    else:
        db.execute(
            "INSERT INTO orders (status, total_cents, late, ref, shop_id) VALUES (?, ?, ?, ?, ?)",
            (*values, order["ref"], shop_id),
        )
    db.commit()


def run(db_path: str, client: httpx.Client) -> int:
    """Sync everything changed since the last run. Returns how many orders were saved."""
    db = connect(db_path)
    since = load_cursor(db)
    saved = 0
    while True:
        orders, since = fetch_orders(client, since)
        if not orders:
            break
        for order in orders:
            try:
                save_order(db, order)
                saved += 1
            except Exception as exc:
                log.warning("skipping order %s: %s", order.get("ref"), exc)
        save_cursor(db, since)
    db.close()
    log.info("saved %d orders", saved)
    return saved


def handle_webhook(db_path: str, order: dict) -> None:
    """Called by the web server, one thread per request."""
    db = connect(db_path)
    try:
        save_order(db, order)
    finally:
        db.close()
