# Toronto Homicides ETL Pipeline

I built this as an end-to-end ETL pipeline: it pulls homicide data from a
public Toronto Police API, cleans and restructures it with pandas, and loads
it into a PostgreSQL database set up as a star schema.

The core pipeline (`main.py`) runs completely on its own — no Airflow
required. I also added an optional Airflow DAG on top of it so it can be
scheduled and orchestrated automatically, but that part is entirely
optional. If you just want to run the pipeline once, skip straight to
**Quick Start** below.

## Data Source
Toronto Police Service Open Data — Homicides (ArcGIS Feature Service)

## Architecture

```
API (ArcGIS)
    ↓
Extract (extract.py — requests)
    ↓
Transform (transform.py — pandas)
    ↓
Load (load.py — psycopg2 → PostgreSQL)
    ↓
SQL Analysis
```

## Project Structure
```
Toronto-Police-ETL/
├── main.py                        # Run the pipeline directly, no Airflow needed
├── extract.py                     # Pulls raw JSON from the ArcGIS API
├── transform.py                   # Cleans the data and builds the star schema
├── load.py                        # Loads everything into PostgreSQL
├── sql/
│   └── create_tables.sql          # Table definitions
├── dags/
│   └── homicides_etl_dag.py       # Optional: Airflow DAG that runs this daily
├── requirements.txt               # Core pipeline dependencies
├── requirements-airflow.txt       # Extra dependency, only needed for Airflow
├── .env                           # DB credentials, not committed
└── .gitignore
```

## Database Schema
Star schema, four main tables:

- **`dim_division`** — police division lookup
- **`dim_date`** — unique dates, with year/month broken out
- **`dim_homicide_type`** — homicide type lookup
- **`fact_incidents`** — one row per incident, referencing the three dimension tables by ID
- **`raw_homicides`** — landing table for the raw API response before transformation

## How Each Script Works

**`extract.py`**
Hits the ArcGIS Feature Service endpoint, pulls the JSON response, grabs the `features` list.

**`transform.py`**
Flattens the nested JSON into a DataFrame, renames the API's fields into something
cleaner (`OCC_DATE` → `full_date`, etc.), converts the date, drops any rows
missing key fields, and builds out the dimension tables plus the fact table
by merging in the generated IDs.

**`load.py`**
Pulls DB credentials from a `.env` file, runs `create_tables.sql` to make sure
the tables exist, then inserts everything with `ON CONFLICT DO NOTHING` so I
can re-run the pipeline without duplicating data.

**`main.py`**
Runs extract → transform → load in order, with logging at each step. This is
the only file you need to actually run the pipeline.

---

## Quick Start (just run the pipeline, no Airflow)

1. Install the core dependencies:
```bash
pip install -r requirements.txt
```

2. Create a `.env` file in the project root with your database credentials:
```
DB_NAME=your_database_name
DB_USER=your_postgres_username
DB_PASSWORD=your_postgres_password
DB_HOST=localhost
DB_PORT=5432
```

3. Make sure PostgreSQL is running and reachable.

4. Run it:
```bash
python main.py
```

That's it. This does not require Airflow, Docker, or anything else — just Python and a running Postgres instance.

Here's what a successful run looks like:
```
Pipeline started
Starting extract step
Requesting Toronto homicide data from API
Extraction completed with status code 200
Starting transform step
Starting load step
Preparing to load 17 rows into dim_division
Preparing to load 3 rows into dim_homicide_type
Preparing to load 1302 rows into dim_date
Preparing to load 1531 rows into fact_incidents
Load step committed successfully
Pipeline finished successfully
```

---

## Optional: Orchestrating with Airflow

`dags/homicides_etl_dag.py` wraps the same extract/transform/load functions
as three separate Airflow tasks:

```
extract >> transform >> load
```

Split into three tasks instead of one script so that if something fails
partway — say the DB connection drops during load — Airflow can retry just
that task instead of re-hitting the API and re-running the transform from
scratch. Tasks hand off data to each other via temp files on disk (JSON for
the raw extract, CSV for each transformed table) instead of Airflow's XCom,
since XCom isn't a good fit for passing full DataFrames around. Scheduled
`@daily`, with up to 2 retries and a 5-minute delay on failure.

**If you already have Airflow running:** drop `dags/homicides_etl_dag.py`
into your `dags/` folder, along with `extract.py`, `transform.py`, and
`load.py` (the DAG imports them directly), make sure the packages in
`requirements.txt` are available in your Airflow environment, and set your
DB credentials wherever the DAG runs. That's it.

**If you don't have Airflow set up locally:** this needs a separate Python
3.8–3.12 environment (Airflow 2.9.3 isn't compatible with 3.13+) plus
`requirements-airflow.txt` installed on top of `requirements.txt`. Full
setup steps are in Airflow's own
[quick start docs](https://airflow.apache.org/docs/apache-airflow/stable/start.html) —
not duplicated here, since the pipeline itself doesn't depend on any of it.

## Problems I Ran Into
1. **API connection issues** — had to fix some invalid endpoint / 404 errors early on
2. **JSON structure** — took a bit to figure out the `features` → `properties` nesting
3. **Column naming mismatches** — got a few pandas `KeyError`s from case-sensitive column names
4. **Idempotent loads** — added `ON CONFLICT DO NOTHING` so re-running the pipeline doesn't duplicate rows
5. **DB connection errors** — fixed by moving credentials into env variables instead of hardcoding them
6. **Stale database objects** — at one point some old SQL views I'd created earlier while exploring the data had the same names as my actual tables, which silently stopped `CREATE TABLE IF NOT EXISTS` from creating the real ones. Took a bit to track down.
7. **Mixing pipeline and orchestration dependencies** — initially installed everything into one Airflow-specific virtual environment, which meant the core pipeline wouldn't run without Airflow installed too. Split the dependencies into `requirements.txt` and `requirements-airflow.txt` so the pipeline stands on its own.

## Notes
I'm also working on an ELT version of this as a separate branch of the project — loading raw data first and doing the transformation inside the database instead.
