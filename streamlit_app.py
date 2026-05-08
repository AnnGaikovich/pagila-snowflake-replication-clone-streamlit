import streamlit as st
from snowflake.snowpark.context import get_active_session

# Get the active Snowpark session
session = get_active_session()

st.set_page_config(page_title="Snowflake Environment Provisioner", layout="wide")

# UI Styling: Static Nano-logs (4px) on dark background with horizontal scroll
st.markdown("""
    <style>
    .main { background-color: #f5f7f9; }
    
    /* Main Action Button */
    div.stButton > button:first-child {
        width: 100%;
        border-radius: 8px;
        height: 3.5em;
        background-color: #0072C6;
        color: white;
        font-weight: 600;
        font-size: 16px;
        border: none;
        transition: all 0.3s ease;
    }
    
    div.stButton > button:first-child:hover {
        background-color: #005A9E;
        transform: translateY(-2px);
    }

    /* Fixed Nano-logs (4px) - No Hover Effect */
    .micro-log {
        font-family: 'Courier New', monospace;
        font-size: 4px; 
        line-height: 1.0;
        margin: 0;
        padding: 0px 2px;
        letter-spacing: -0.1px;
        white-space: nowrap;  
    }
    
    .log-success { color: #4CAF50; }
    .log-error { color: #F44336; }
    
    /* Dark minimalist container with horizontal scroll */
    .log-container {
        max-height: 120px;
        overflow-y: auto;
        overflow-x: auto;      
        background: #0a0a0a; 
        padding: 4px;
        border-radius: 2px;
        border: 1px solid #1a1a1a;
        white-space: nowrap;   
    }

    /* Compact Alert (default colors, only size reduction) */
    .stAlert {
        padding: 0.1rem 0.3rem !important;
        margin-bottom: 2px !important;
    }
    .stAlert div { font-size: 0.7rem !important; }
    </style>
    """, unsafe_allow_html=True)

st.title("Snowflake DB Clone & Governance Tool")
st.caption("Automated environment cloning with Ownership transfer.")

# Configuration Sidebar
with st.sidebar:
    st.header("Global Settings")
    overwrite = st.toggle("Overwrite Target Database", value=True)
    st.divider()
    current_role = session.get_current_role()
    st.info(f"Executing as: {current_role}")

# Input Layout
col1, col2 = st.columns(2)
with col1:
    st.subheader("Database")
    source_db = st.text_input("Source", value="PAGILA_DB")
    target_db = st.text_input("Target", value="PAGILA_DEV_CLONE")

with col2:
    st.subheader("Roles")
    owner_role = st.text_input("Owner", value="DEVELOPMENT")
    readonly_role = st.text_input("Read-only", value="READ_ONLY_ROLE")

# Compact database check
check_db_sql = f"SHOW DATABASES LIKE '{target_db.upper()}'"
db_exists = False
try:
    db_check_result = session.sql(check_db_sql).collect()
    if db_check_result:
        db_exists = True
        st.warning(f"⚠️ '{target_db}' exists. Overwriting.", icon=None)
except Exception:
    pass

def run_sql(sql: str):
    try:
        session.sql(sql).collect()
        return True, None
    except Exception as e:
        return False, str(e)

if st.button("Deploy Environment"):
    safe_source = f'"{source_db}"'
    safe_target = f'"{target_db}"'
    safe_owner = f'"{owner_role}"'
    safe_readonly = f'"{readonly_role}"'
    current_role_raw = session.get_current_role()

    commands = []
    
    # 1. Lifecycle with privilege reclamation
    if db_exists and overwrite:
        commands.append(f"GRANT OWNERSHIP ON DATABASE {safe_target} TO ROLE {current_role_raw} REVOKE CURRENT GRANTS")
        commands.append(f"DROP DATABASE {safe_target}")
    commands.append(f"CREATE DATABASE {safe_target} CLONE {safe_source}")

    # 2. Ownership & Permissions
    obj_types = ["SCHEMAS", "TABLES", "VIEWS", "STAGES", "FILE FORMATS", "PROCEDURES", "FUNCTIONS"]
    commands.append(f"GRANT OWNERSHIP ON DATABASE {safe_target} TO ROLE {safe_owner} COPY CURRENT GRANTS")
    for obj in obj_types:
        commands.append(f"GRANT OWNERSHIP ON ALL {obj} IN DATABASE {safe_target} TO ROLE {safe_owner} COPY CURRENT GRANTS")

    for obj in ["SCHEMAS", "TABLES", "VIEWS", "FUNCTIONS", "PROCEDURES"]:
        commands.append(f"GRANT ALL PRIVILEGES ON FUTURE {obj} IN DATABASE {safe_target} TO ROLE {safe_owner}")
    
    commands.append(f"GRANT USAGE ON DATABASE {safe_target} TO ROLE {safe_readonly}")
    commands.append(f"GRANT USAGE ON ALL SCHEMAS IN DATABASE {safe_target} TO ROLE {safe_readonly}")
    commands.append(f"GRANT SELECT ON ALL TABLES IN DATABASE {safe_target} TO ROLE {safe_readonly}")

    # Execution Interface with fixed 4px logs and full command display
    log_placeholder = st.empty()
    log_html = '<div class="log-container">'
    progress = st.progress(0)
    
    for i, cmd in enumerate(commands):
        success, err = run_sql(cmd)
        status_class = "log-success" if success else "log-error"
        msg = f"OK:{cmd}" if success else f"ERR:{err}"
        
        log_html += f'<p class="micro-log {status_class}">{msg}</p>'
        log_placeholder.markdown(log_html + '</div>', unsafe_allow_html=True)
        
        if not success:
            st.stop()
        
        progress.progress((i + 1) / len(commands))
    
    st.success("Done.")