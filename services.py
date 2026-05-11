from __future__ import annotations

import pandas as pd

from mock_mongo import INVENTORY, ORDERS, TICKETS, TODAY


def load_orders() -> pd.DataFrame:
    rows = []
    for order in ORDERS:
        rows.append(
            {
                "id": order["_id"],
                "customer": order["customer"]["name"],
                "segment": order["customer"]["segment"],
                "region": order["region"],
                "channel": order["channel"],
                "status": order["status"],
                "payment_status": order["payment_status"],
                "warehouse": order["warehouse"],
                "total": order["total"],
                "items": order["items"],
                "created_at": pd.to_datetime(order["created_at"]),
                "promised_delivery": pd.to_datetime(order["promised_delivery"]),
            }
        )
    return pd.DataFrame(rows)


def load_tickets() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "id": ticket["_id"],
            "order_id": ticket["order_id"],
            "priority": ticket["priority"],
            "category": ticket["category"],
            "status": ticket["status"],
            "created_at": pd.to_datetime(ticket["created_at"]),
        }
        for ticket in TICKETS
    )


def load_inventory() -> pd.DataFrame:
    return pd.DataFrame(INVENTORY)


def filter_orders(
    orders: pd.DataFrame,
    regions: list[str],
    statuses: list[str],
    warehouses: list[str],
) -> pd.DataFrame:
    filtered = orders.copy()

    if regions:
        filtered = filtered[filtered["region"].isin(regions)]
    if statuses:
        filtered = filtered[filtered["status"].isin(statuses)]
    if warehouses:
        filtered = filtered[filtered["warehouse"].isin(warehouses)]

    return filtered


def enrich_risk_flags(orders: pd.DataFrame, tickets: pd.DataFrame) -> pd.DataFrame:
    open_ticket_order_ids = set(tickets[tickets["status"] == "Open"]["order_id"])
    enriched = orders.copy()
    today = pd.to_datetime(TODAY)
    enriched["days_until_delivery"] = (enriched["promised_delivery"] - today).dt.days
    enriched["has_open_ticket"] = enriched["id"].isin(open_ticket_order_ids)
    enriched["is_late"] = (enriched["status"] == "Processing") & (enriched["days_until_delivery"] < 0)
    enriched["is_due_today"] = (enriched["status"] == "Processing") & (enriched["days_until_delivery"] == 0)
    enriched["risk_score"] = (
        enriched["is_late"].astype(int) * 60
        + enriched["is_due_today"].astype(int) * 25
        + enriched["has_open_ticket"].astype(int) * 20
        + (enriched["payment_status"] == "Pending").astype(int) * 15
    )
    return enriched.sort_values(["risk_score", "total"], ascending=False)


def summarize_operations(orders: pd.DataFrame, tickets: pd.DataFrame, inventory: pd.DataFrame) -> dict[str, float]:
    active_orders = orders[orders["status"] != "Cancelled"]
    delivered_orders = orders[orders["status"] == "Delivered"]
    open_tickets = tickets[tickets["status"] == "Open"]
    low_stock = inventory[inventory["stock"] <= inventory["reorder_level"]]

    revenue = float(active_orders["total"].sum()) if not active_orders.empty else 0.0
    delivered_rate = len(delivered_orders) / len(active_orders) if len(active_orders) else 0.0

    return {
        "revenue": revenue,
        "active_orders": int(len(active_orders)),
        "delivered_rate": float(delivered_rate),
        "open_tickets": int(len(open_tickets)),
        "low_stock_items": int(len(low_stock)),
    }


def revenue_by_day(orders: pd.DataFrame) -> pd.DataFrame:
    active_orders = orders[orders["status"] != "Cancelled"]
    if active_orders.empty:
        return pd.DataFrame(columns=["created_at", "total"])

    return (
        active_orders.assign(created_at=active_orders["created_at"].dt.date)
        .groupby("created_at", as_index=False)["total"]
        .sum()
        .sort_values("created_at")
    )


def totals_by_dimension(orders: pd.DataFrame, dimension: str) -> pd.DataFrame:
    active_orders = orders[orders["status"] != "Cancelled"]
    if active_orders.empty:
        return pd.DataFrame(columns=[dimension, "total"])

    return (
        active_orders.groupby(dimension, as_index=False)["total"]
        .sum()
        .sort_values("total", ascending=False)
    )


def low_stock_items(inventory: pd.DataFrame) -> pd.DataFrame:
    low_stock = inventory[inventory["stock"] <= inventory["reorder_level"]].copy()
    low_stock["missing_to_target"] = low_stock["reorder_level"] - low_stock["stock"]
    return low_stock.sort_values("missing_to_target", ascending=False)


def source_documents() -> dict[str, list[dict]]:
    return {
        "orders": [_serialize_dates(document) for document in ORDERS],
        "tickets": [_serialize_dates(document) for document in TICKETS],
        "inventory": [_serialize_dates(document) for document in INVENTORY],
    }


def _serialize_dates(value):
    if hasattr(value, "isoformat"):
        return value.isoformat()
    if isinstance(value, dict):
        return {key: _serialize_dates(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_serialize_dates(item) for item in value]
    return value
