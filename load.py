from psycopg2.extras import execute_values
import pandas as pd 
import psycopg2
import os
from dotenv import load_dotenv
import logging

#Load database configuration from the .env file so credentials are not hard-coded in the application
load_dotenv()
db_name = os.getenv('DB_NAME')
db_user = os.getenv('DB_USER')
db_password = os.getenv('DB_PASSWORD')
db_host = os.getenv('DB_HOST', 'localhost')
db_port = os.getenv('DB_PORT', '5432')

#Fail early if any required database settings are missing
if not all([db_name, db_user, db_password,db_host,db_port]):
    raise ValueError('Missing one or more required database environment variables.')

def load(data):
    conn = psycopg2.connect(
        dbname = db_name,
        user = db_user,
        password = db_password,
        host = db_host,
        port = db_port
    )

    cursor = conn.cursor()

    #Create tables from SQL file
    with open('sql/create_tables.sql', 'r') as f:
        cursor.execute(f.read())
    
    # Insert dim_division
    dim_division_rows = [
        (row.division_id, row.division_name)
        for row in data["dim_division"].itertuples(index=False)
    ]
    logging.info("Preparing to load %s rows into dim_division", len(dim_division_rows))

    execute_values(
        cursor,
        """
        INSERT INTO dim_division (division_id, division_name)
        VALUES %s
        ON CONFLICT (division_name) DO NOTHING
        """,
        dim_division_rows
    )

    # Insert dim_homicide_type
    dim_homicide_rows = [
        (row.homicide_type_id, row.homicide_type)
        for row in data["dim_homicide_type"].itertuples(index=False)
    ]
    logging.info('Preparing to load %s rows into dim_homicide_type', len(dim_homicide_rows))

    execute_values(
        cursor,
        """
        INSERT INTO dim_homicide_type (homicide_type_id, homicide_type)
        VALUES %s
        ON CONFLICT (homicide_type) DO NOTHING
        """,
        dim_homicide_rows
    )

    # Insert dim_date
    dim_date_rows = [
        (row.date_id, row.full_date, int(row.year), int(row.month))
        for row in data["dim_date"].itertuples(index=False)
    ]
    logging.info('Preparing to load %s rows into dim_date', len(dim_date_rows))

    execute_values(
        cursor,
        """
        INSERT INTO dim_date (date_id, full_date, year, month)
        VALUES %s
        ON CONFLICT (full_date) DO NOTHING
        """,
        dim_date_rows
    )

    # Insert fact_incidents
    fact_rows = [
        (
            int(row.incident_id),
            int(row.division_id),
            int(row.homicide_type_id),
            int(row.date_id)
        )
        for row in data["fact_incidents"].itertuples(index=False)
    ]
    logging.info('Preparing to load %s rows into fact_incidents', len(fact_rows))

    execute_values(
        cursor,
        """
        INSERT INTO fact_incidents (incident_id, division_id, homicide_type_id, date_id)
        VALUES %s
        ON CONFLICT (incident_id) DO NOTHING
        """,
        fact_rows
    )

    conn.commit()
    logging.info('Load step committed successfully')
    cursor.close()
    conn.close()
