# Snowflake DB Clone & Governance Tool

Production‑ready Streamlit app that clones any Snowflake database, transfers **full ownership** to a development role, and grants **read‑only access** – all with one click.

## Architecture

- **Source DB**: `PAGILA_DB` (replicated from local PostgreSQL via Airbyte)  
- **Target DB**: `PAGILA_DEV_CLONE`  
- **Permissions**:
  - `DEVELOPMENT` role → full ownership of the cloned database + all objects (existing + future)
  - `READ_ONLY_ROLE` → `USAGE` + `SELECT` on all current and future schemas/tables

   
Prepare Snowflake roles (run once as ACCOUNTADMIN)

## sql
CREATE ROLE IF NOT EXISTS DEVELOPMENT;
CREATE ROLE IF NOT EXISTS READ_ONLY_ROLE;
GRANT ROLE DEVELOPMENT TO USER <your_username>;
GRANT ROLE READ_ONLY_ROLE TO USER <your_username>;

## Create the Streamlit app inside Snowflake

- Snowsight → Streamlit → + New Streamlit App
- Name it, choose any database/schema, paste streamlit_app.py
- Run the app
- Use the app
- Set Source database (e.g., PAGILA_DB)
- Set Target database (e.g., PAGILA_DEV_CLONE)
- Toggle Overwrite if you want to replace an existing database
- Click Deploy Environment

## What the app does (SQL commands)
Step	SQL (simplified)	Purpose
1	`GRANT OWNERSHIP ... REVOKE CURRENT GRANTS`	Take back ownership from previous owner (if overwriting)
2	`DROP DATABASE`	Remove old clone
3	`CREATE DATABASE ... CLONE`	Instant clone of the source
4	`GRANT OWNERSHIP ON DATABASE`	Transfer full ownership to DEVELOPMENT
5	`GRANT OWNERSHIP ON ALL SCHEMAS/TABLES/VIEWS/STAGES/FILE FORMATS/PROCEDURES/FUNCTIONS`	Transfer ownership of all existing objects
6	`GRANT ALL PRIVILEGES ON FUTURE ...	Give DEVELOPMENT` full control over future objects
7	`GRANT USAGE/SELECT ... to READ_ONLY_ROLE`	Read‑only access to everything

## Why these GRANTs?
- OWNERSHIP transfer – The development role becomes the true owner. This allows it to modify, drop, or grant further permissions without needing ACCOUNTADMIN.
- COPY CURRENT GRANTS – Preserves existing privileges (if any) during ownership transfer.
- FUTURE grants – New schemas, tables, etc., are automatically accessible – no manual intervention later.
- Read‑only role gets only USAGE (to navigate) and SELECT (to read data) – no CREATE, INSERT, UPDATE, or DELETE.
- All commands are executed after cloning because privileges are not cloned with the data.

## Requirements
- Snowflake account with ACCOUNTADMIN role (or equivalent)
- Docker (only if you replicate Pagila locally – not required if you already have a source database in Snowflake)
- Airbyte (optional for initial replication)

