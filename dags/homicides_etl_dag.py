"""
Airflow DAG for the Toronto Homicides ETL pipeline.

Runs extract -> transform -> load daily, as three separate tasks so each
stage can be retried independently on failure (e.g. a DB hiccup during load
doesn't require re-hitting the API or re-running the transform).

Data is handed off between tasks via temp files on disk (JSON for the raw
extract, CSV for each transformed table) rather than Airflow's XCom system,
since XCom is intended for small values and isn't a good fit for full
DataFrames or a raw API payload.

This DAG imports the existing extract/transform/load functions directly
from the project root, so the pipeline logic has a single source of truth
whether it's run via `python main.py` or via Airflow.
"""

import os
import sys
import json
from datetime import datetime, timedelta

import pandas as pd

from airflow import DAG
from airflow.operators.python import PythonOperator

# Make the project root (one level up from this dags/ folder) importable,
# so `from extract import extract` etc. below can find those files.
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.append(PROJECT_ROOT)

from extract import extract
from transform import transform
from load import load

RAW_PATH = "/tmp/homicides_raw.json"
PROCESSED_DIR = "/tmp/homicides_processed"

TABLE_NAMES = ["dim_division", "dim_homicide_type", "dim_date", "fact_incidents"]

default_args = {
    "owner": "yahye",
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
}


def run_extract():
    data = extract()
    with open(RAW_PATH, "w") as f:
        json.dump(data, f)


def run_transform():
    with open(RAW_PATH, "r") as f:
        raw_data = json.load(f)

    clean_data = transform(raw_data)

    os.makedirs(PROCESSED_DIR, exist_ok=True)
    for name in TABLE_NAMES:
        clean_data[name].to_csv(f"{PROCESSED_DIR}/{name}.csv", index=False)


def run_load():
    clean_data = {
        "dim_division": pd.read_csv(f"{PROCESSED_DIR}/dim_division.csv"),
        "dim_homicide_type": pd.read_csv(f"{PROCESSED_DIR}/dim_homicide_type.csv"),
        "dim_date": pd.read_csv(f"{PROCESSED_DIR}/dim_date.csv", parse_dates=["full_date"]),
        "fact_incidents": pd.read_csv(f"{PROCESSED_DIR}/fact_incidents.csv"),
    }
    load(clean_data)


with DAG(
    dag_id="homicides_etl_pipeline",
    description="Extract Toronto homicide data from the ArcGIS API, transform it into a star schema, and load it into PostgreSQL.",
    default_args=default_args,
    schedule="@daily",
    start_date=datetime(2026, 1, 1),
    catchup=False,
    tags=["etl", "homicides", "postgres"],
) as dag:

    extract_task = PythonOperator(
        task_id="extract",
        python_callable=run_extract,
    )

    transform_task = PythonOperator(
        task_id="transform",
        python_callable=run_transform,
    )

    load_task = PythonOperator(
        task_id="load",
        python_callable=run_load,
    )

    extract_task >> transform_task >> load_task
