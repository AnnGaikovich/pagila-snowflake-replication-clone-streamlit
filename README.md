# Snowflake Pagila Clone Tool

One‑click environment: local Pagila (PostgreSQL) → Airbyte → Snowflake → Streamlit app that clones the database and grants proper permissions to `DEVELOPMENT` and `READ_ONLY_ROLE`.

## Architecture
- **PostgreSQL (Pagila)** – Docker Compose with sample data.
- **Airbyte** – replicates all tables to Snowflake (Full refresh | Overwrite).
- **Streamlit (Snowflake native)** – clones `PAGILA_DB` to a new database and issues granular privileges.

## Quick start
1. **Start Pagila**  
   ```bash
   docker compose up -d
   ```
2. **Set up Airbyte**  
   - Source: Postgres (`host.docker.internal:5432`, database `pagila`, user `postgres`, password `123456`).  
   - Destination: Snowflake (your account, warehouse, role `ACCOUNTADMIN`).  
   - Connection: all tables (skip materialized views or refresh them later).  
3. **Prepare Snowflake roles**  
   ```sql
   CREATE ROLE IF NOT EXISTS DEVELOPMENT;
   CREATE ROLE IF NOT EXISTS READ_ONLY_ROLE;
   GRANT ROLE DEVELOPMENT TO USER <you>;
   GRANT ROLE READ_ONLY_ROLE TO USER <you>;
   ```
4. **Create Streamlit app** inside Snowflake → paste the code from `streamlit_app.py`. Run it.

## Why these GRANTs?
- `ALL PRIVILEGES ON DATABASE | ALL SCHEMAS | ALL TABLES` → full control for developers (but `OWNERSHIP` stays with admin).  
- `ALL PRIVILEGES ON FUTURE SCHEMAS/TABLES` → new objects automatically inherit full rights.  
- `USAGE ON DATABASE/SCHEMAS + SELECT ON ALL TABLES` → read‑only role can navigate and query.
- `USAGE + SELECT ON FUTURE` → future schemas/tables also become readable.

All grants are executed after cloning because permissions are not cloned with the data.

## Requirements
Docker, Airbyte (local or cloud), Snowflake account, role ACCOUNTADMIN for the app.

## GIT Repository
snowflake-pagila-clone-tool