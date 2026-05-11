from __future__ import annotations

import streamlit as st

from services import (
    enrich_risk_flags,
    filter_orders,
    load_inventory,
    load_orders,
    load_tickets,
    low_stock_items,
    revenue_by_day,
    source_documents,
    summarize_operations,
    totals_by_dimension,
)


st.set_page_config(
    page_title="Octavius Operations",
    page_icon="O",
    layout="wide",
)


@st.cache_data
def get_data():
    return load_orders(), load_tickets(), load_inventory()


orders, tickets, inventory = get_data()

st.title("Octavius Operations")
st.caption(
    "A Streamlit operations dashboard for a small e-commerce team using mocked Mongo-style documents."
)

with st.sidebar:
    st.header("Scenario")
    st.write(
        "The operations lead needs to understand revenue, delayed orders, support tickets, and inventory risks before the daily standup."
    )

    st.header("Filters")
    selected_regions = st.multiselect(
        "Region",
        sorted(orders["region"].unique()),
        default=sorted(orders["region"].unique()),
    )
    selected_statuses = st.multiselect(
        "Order status",
        sorted(orders["status"].unique()),
        default=sorted(orders["status"].unique()),
    )
    selected_warehouses = st.multiselect(
        "Warehouse",
        sorted(orders["warehouse"].unique()),
        default=sorted(orders["warehouse"].unique()),
    )

filtered_orders = filter_orders(
    orders,
    regions=selected_regions,
    statuses=selected_statuses,
    warehouses=selected_warehouses,
)
risk_orders = enrich_risk_flags(filtered_orders, tickets)
summary = summarize_operations(filtered_orders, tickets, inventory)

metric_1, metric_2, metric_3, metric_4, metric_5 = st.columns(5)
metric_1.metric("Revenue", f"${summary['revenue']:,.2f}")
metric_2.metric("Active Orders", f"{summary['active_orders']}")
metric_3.metric("Delivered Rate", f"{summary['delivered_rate']:.0%}")
metric_4.metric("Open Tickets", f"{summary['open_tickets']}")
metric_5.metric("Low Stock", f"{summary['low_stock_items']}")

st.divider()

left_chart, right_chart = st.columns((1.4, 1))

with left_chart:
    st.subheader("Revenue Trend")
    st.line_chart(revenue_by_day(filtered_orders), x="created_at", y="total", height=320)

with right_chart:
    st.subheader("Revenue By Region")
    st.bar_chart(totals_by_dimension(filtered_orders, "region"), x="region", y="total", height=320)

left_panel, right_panel = st.columns(2)

with left_panel:
    st.subheader("Orders Requiring Attention")
    attention = risk_orders[risk_orders["risk_score"] > 0]
    st.dataframe(
        attention[
            [
                "id",
                "customer",
                "status",
                "payment_status",
                "warehouse",
                "promised_delivery",
                "has_open_ticket",
                "risk_score",
            ]
        ],
        use_container_width=True,
        hide_index=True,
        column_config={
            "promised_delivery": st.column_config.DateColumn("Promised Delivery"),
        },
    )

with right_panel:
    st.subheader("Inventory Reorder List")
    st.dataframe(
        low_stock_items(inventory),
        use_container_width=True,
        hide_index=True,
    )

bottom_left, bottom_right = st.columns(2)

with bottom_left:
    st.subheader("Revenue By Channel")
    st.bar_chart(totals_by_dimension(filtered_orders, "channel"), x="channel", y="total", height=280)

with bottom_right:
    st.subheader("Open Support Tickets")
    open_tickets = tickets[tickets["status"] == "Open"].sort_values("created_at")
    st.dataframe(
        open_tickets,
        use_container_width=True,
        hide_index=True,
        column_config={
            "created_at": st.column_config.DateColumn("Created At"),
        },
    )

st.subheader("Order Explorer")
st.dataframe(
    risk_orders,
    use_container_width=True,
    hide_index=True,
    column_config={
        "total": st.column_config.NumberColumn("Total", format="$%.2f"),
        "created_at": st.column_config.DateColumn("Created At"),
        "promised_delivery": st.column_config.DateColumn("Promised Delivery"),
    },
)

with st.expander("Mocked Mongo-style source documents"):
    documents = source_documents()
    st.write("Orders")
    st.json(documents["orders"])
    st.write("Support tickets")
    st.json(documents["tickets"])
    st.write("Inventory")
    st.json(documents["inventory"])
