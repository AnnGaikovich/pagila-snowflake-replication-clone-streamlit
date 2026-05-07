import streamlit as st
from snowflake.snowpark.context import get_active_session

# Get the active Snowpark session (the role that runs the app)
session = get_active_session()

st.set_page_config(page_title="Snowflake DB Clone Tool", layout="centered")
st.title("Snowflake DB Clone Tool")
st.markdown("Clone the Pagila database and set up proper permissions for Development and Read-only roles")

# --- Input parameters ---
col1, col2 = st.columns(2)
with col1:
    target_db = st.text_input("Target database name (new)", value="PAGILA_CLONE")
    owner_role = st.text_input("Owner role (development)", value="DEVELOPMENT")
with col2:
    source_db = st.text_input("Source database (clone from)", value="PAGILA_DB")
    # Исправлено: роль по умолчанию теперь READ_ONLY_ROLE (как в вашей системе)
    readonly_role = st.text_input("Read-only role", value="READ_ONLY_ROLE")

overwrite = st.checkbox("Drop existing target database if it exists", value=True)

# --- Safe SQL execution function ---
def run_sql(sql: str) -> tuple[bool, str]:
    """Execute SQL and return (success, message)"""
    try:
        session.sql(sql).collect()
        return True, f"Executed: {sql[:100]}{'…' if len(sql) > 100 else ''}"
    except Exception as e:
        return False, f"Error: {str(e)}"

# --- Main action ---
if st.button("Clone Database and Grant Permissions", type="primary"):
    # Check if target database already exists
    check_sql = f"SHOW DATABASES LIKE '{target_db}'"
    result = session.sql(check_sql).collect()
    db_exists = len(result) > 0

    if db_exists and not overwrite:
        st.error(f"Database '{target_db}' already exists. Enable the checkbox to overwrite.")
        st.stop()

    # Safe quoting of identifiers
    safe_target = f'"{target_db}"'
    safe_source = f'"{source_db}"'
    safe_owner = f'"{owner_role}"'
    safe_readonly = f'"{readonly_role}"'

    sql_commands = []

    # 1. Drop existing database if needed
    if db_exists and overwrite:
        sql_commands.append(f"DROP DATABASE IF EXISTS {safe_target};")

    # 2. Clone the source database
    sql_commands.append(f"CREATE DATABASE {safe_target} CLONE {safe_source};")

    # 3. Grants for the Development role
    owner_grants = [
        f"GRANT ALL PRIVILEGES ON DATABASE {safe_target} TO ROLE {safe_owner};",
        f"GRANT ALL PRIVILEGES ON ALL SCHEMAS IN DATABASE {safe_target} TO ROLE {safe_owner};",
        f"GRANT ALL PRIVILEGES ON ALL TABLES IN DATABASE {safe_target} TO ROLE {safe_owner};",
        f"GRANT ALL PRIVILEGES ON FUTURE SCHEMAS IN DATABASE {safe_target} TO ROLE {safe_owner};",
        f"GRANT ALL PRIVILEGES ON FUTURE TABLES IN DATABASE {safe_target} TO ROLE {safe_owner};"
    ]
    sql_commands.extend(owner_grants)

    # 4. Grants for the Read-only role
    readonly_grants = [
        f"GRANT USAGE ON DATABASE {safe_target} TO ROLE {safe_readonly};",
        f"GRANT USAGE ON ALL SCHEMAS IN DATABASE {safe_target} TO ROLE {safe_readonly};",
        f"GRANT SELECT ON ALL TABLES IN DATABASE {safe_target} TO ROLE {safe_readonly};",
        f"GRANT USAGE ON FUTURE SCHEMAS IN DATABASE {safe_target} TO ROLE {safe_readonly};",
        f"GRANT SELECT ON FUTURE TABLES IN DATABASE {safe_target} TO ROLE {safe_readonly};"
    ]
    sql_commands.extend(readonly_grants)

    # --- Display planned SQL ---
    st.subheader("📜 SQL commands to be executed")
    for cmd in sql_commands:
        st.code(cmd, language="sql")

    # --- Execute with progress bar ---
    progress_bar = st.progress(0)
    status_placeholder = st.empty()

    all_success = True
    for i, cmd in enumerate(sql_commands):
        status_placeholder.text(f"Executing: {cmd[:80]}…")
        success, msg = run_sql(cmd)
        if success:
            st.success(msg)
        else:
            st.error(msg)
            all_success = False
            break
        progress_bar.progress((i + 1) / len(sql_commands))

    if all_success:
        status_placeholder.text("Database cloning and permission grants completed successfully!")
    else:
        status_placeholder.text("Process finished with errors.")

    # --- Explanation of GRANTs (inside expander) ---
    with st.expander("Why these GRANTs were used"):
        st.markdown(f"""
        ### For the Owner role (`{owner_role}`):
        - **`ALL PRIVILEGES ON DATABASE`** – Grants full control over the database (create schemas, modify settings, drop database) but does **not** transfer `OWNERSHIP`.
        - **`ALL PRIVILEGES ON ALL SCHEMAS/TABLES`** – Applies full control immediately to all existing schemas and tables.
        - **`ALL PRIVILEGES ON FUTURE SCHEMAS/TABLES`** – Ensures that any new schemas or tables created later will automatically receive the same full privileges. This is critical for a development role to continue working without manual intervention.

        *Why not `OWNERSHIP`?*  
        Keeping `OWNERSHIP` with the administrative role (the one running the app) allows us to later drop the database or transfer ownership without requiring extra privileges.

        ### For the Read-only role (`{readonly_role}`):
        - **`USAGE ON DATABASE/SCHEMAS`** – Required to navigate and see the database and its schemas (without `USAGE`, the role cannot even "see" the objects).
        - **`SELECT ON ALL TABLES`** – Allows reading data from all existing tables.
        - **`FUTURE USAGE/SELECT`** – Automatically grants the same minimal permissions on any new schemas and tables that will be created in the future.

        *Why no `CREATE`, `INSERT`, `UPDATE`, `DELETE`?*  
        A read-only role must only be able to view data, never modify the structure or content.

        ---
        **Note:** All grants are executed **after cloning** because permissions are not copied along with the data during a `CLONE` operation.
        """)

    st.info("💡 Make sure the role running this app (e.g., ACCOUNTADMIN) has sufficient privileges to create databases, clone them, and grant permissions.")