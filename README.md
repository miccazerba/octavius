# Octavius

Octavius is a Streamlit operations dashboard for a small e-commerce team. It uses mocked Mongo-style documents to simulate orders, support tickets, and inventory records, then turns that data into metrics and dashboards for a daily operations review.

## Real-World Scenario

An e-commerce operations lead starts the day with three questions:

- Which orders are at risk of being late?
- Which support tickets need attention?
- Which inventory items should be reordered soon?

Octavius answers those questions with a single dashboard. The project is intentionally small, but it mirrors a realistic workflow: document-style data, transformation logic, business rules, KPIs, charts, and interactive filtering.

## Features

- Mocked Mongo-style data for orders, tickets, and inventory.
- A Python service layer for loading, filtering, enriching, and summarizing data.
- Risk scoring for orders based on lateness, open tickets, and pending payments.
- Streamlit dashboard with filters, KPIs, charts, tables, and raw document inspection.
- No external database required.

## Stack

- Python 3.11+
- Streamlit
- Pandas

## Project Structure

```text
Octavius/
  app.py
  mock_mongo.py
  services.py
  requirements.txt
  README.md
```

## Installation

```bash
python -m venv .venv
source .venv/Scripts/activate
pip install -r requirements.txt
```

## Run

```bash
streamlit run app.py
```

The dashboard will open at:

```text
http://localhost:8501
```

## What This Demonstrates

- Building an interactive dashboard with Streamlit.
- Transforming nested document data into analytical tables.
- Creating business rules such as order risk scoring.
- Presenting operational metrics for a practical use case.
- Keeping backend logic separate from the dashboard interface.
