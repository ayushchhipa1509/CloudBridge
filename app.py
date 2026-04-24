"""
CloudBridge — OCI → Azure Data Transfer UI
Run:  streamlit run app.py
"""

import os
import time
import streamlit as st
import pandas as pd
from datetime import datetime
from dotenv import load_dotenv

from core.oci_client import (
    OCI_REGIONS, build_oci_config, connect_oci,
    list_buckets, list_objects,
)
from core.azure_client import (
    connect_azure, list_storage_accounts,
    get_blob_service_client, list_containers, create_container,
)
from core.transfer import transfer_single_object

load_dotenv()

# ================================================================
#  PAGE CONFIG
# ================================================================
st.set_page_config(
    page_title="CloudBridge — OCI to Azure",
    page_icon="🌉",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ================================================================
#  CUSTOM CSS
# ================================================================
st.markdown("""
<style>
/* ── Google Font ────────────────────────────────────────────── */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

/* ── Header gradient ───────────────────────────────────────── */
.main-header {
    background: linear-gradient(135deg, #6C63FF 0%, #3B82F6 50%, #06B6D4 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    font-size: 2.8rem;
    font-weight: 800;
    letter-spacing: -1px;
    margin-bottom: 0;
}
.sub-header {
    color: #94A3B8;
    font-size: 1.05rem;
    font-weight: 400;
    margin-top: -8px;
    margin-bottom: 28px;
}

/* ── Glass cards ───────────────────────────────────────────── */
.glass-card {
    background: rgba(255, 255, 255, 0.03);
    border: 1px solid rgba(255, 255, 255, 0.06);
    border-radius: 16px;
    padding: 24px;
    margin-bottom: 20px;
    backdrop-filter: blur(12px);
}
.glass-card h3 {
    margin-top: 0;
    font-weight: 600;
    font-size: 1.1rem;
}

/* ── Status badges ─────────────────────────────────────────── */
.badge {
    display: inline-block;
    padding: 4px 14px;
    border-radius: 20px;
    font-size: 0.78rem;
    font-weight: 600;
    letter-spacing: 0.3px;
}
.badge-connected {
    background: rgba(16, 185, 129, 0.15);
    color: #10B981;
    border: 1px solid rgba(16, 185, 129, 0.3);
}
.badge-disconnected {
    background: rgba(239, 68, 68, 0.12);
    color: #EF4444;
    border: 1px solid rgba(239, 68, 68, 0.25);
}

/* ── Metric cards ──────────────────────────────────────────── */
.metric-card {
    background: rgba(255,255,255,0.03);
    border: 1px solid rgba(255,255,255,0.06);
    border-radius: 14px;
    padding: 20px 24px;
    text-align: center;
}
.metric-value {
    font-size: 2.2rem;
    font-weight: 700;
}
.metric-label {
    font-size: 0.85rem;
    color: #94A3B8;
    margin-top: 4px;
}

/* ── Log area ──────────────────────────────────────────────── */
.log-area {
    max-height: 420px;
    overflow-y: auto;
    padding: 16px;
    background: rgba(0,0,0,0.25);
    border-radius: 12px;
    border: 1px solid rgba(255,255,255,0.05);
    font-family: 'JetBrains Mono', 'Fira Code', monospace;
    font-size: 0.82rem;
    line-height: 1.7;
}
.log-entry { margin: 2px 0; }

/* ── Sidebar polish ────────────────────────────────────────── */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0B0F19 0%, #101829 100%);
}
.sidebar-title {
    font-size: 1.25rem;
    font-weight: 700;
    margin-bottom: 16px;
    background: linear-gradient(90deg, #6C63FF, #06B6D4);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}

/* ── Divider ───────────────────────────────────────────────── */
.section-divider {
    border: none;
    border-top: 1px solid rgba(255,255,255,0.06);
    margin: 24px 0;
}

/* ── Step indicator ────────────────────────────────────────── */
.step-label {
    display: inline-block;
    background: linear-gradient(135deg, #6C63FF, #3B82F6);
    color: white;
    font-size: 0.72rem;
    font-weight: 700;
    padding: 3px 12px;
    border-radius: 20px;
    letter-spacing: 0.5px;
    text-transform: uppercase;
    margin-bottom: 8px;
}

/* ── Button overrides ──────────────────────────────────────── */
.stButton > button {
    border-radius: 10px;
    font-weight: 600;
    transition: all 0.2s ease;
}
.stButton > button:hover {
    transform: translateY(-1px);
    box-shadow: 0 4px 20px rgba(108, 99, 255, 0.3);
}
</style>
""", unsafe_allow_html=True)

# ================================================================
#  SESSION STATE INIT
# ================================================================
_defaults = {
    "oci_connected": False,
    "azure_connected": False,
    "oci_client": None,
    "oci_namespace": None,
    "oci_tenancy_id": None,
    "azure_credential": None,
    "azure_mgmt_client": None,
    "azure_sub_id": None,
    "blob_service_client": None,
    "transfer_complete": False,
    "transfer_stats": None,
    "transfer_log_entries": [],
}
for _k, _v in _defaults.items():
    if _k not in st.session_state:
        st.session_state[_k] = _v


# ================================================================
#  SIDEBAR — CLOUD CONNECTIONS
# ================================================================
with st.sidebar:
    st.markdown('<p class="sidebar-title">☁️ Cloud Connections</p>', unsafe_allow_html=True)

    # ────────────── OCI CONNECTION ──────────────
    with st.expander("🟠 Oracle Cloud (OCI)", expanded=not st.session_state.oci_connected):
        if st.session_state.oci_connected:
            st.markdown(
                f'<span class="badge badge-connected">● Connected</span>',
                unsafe_allow_html=True,
            )
            st.caption(f"Namespace: `{st.session_state.oci_namespace}`")
            if st.button("Disconnect", key="disconnect_oci"):
                st.session_state.oci_connected = False
                st.session_state.oci_client = None
                st.session_state.oci_namespace = None
                st.rerun()
        else:
            st.markdown(
                '<span class="badge badge-disconnected">● Disconnected</span>',
                unsafe_allow_html=True,
            )
            oci_tenancy = st.text_input(
                "Tenancy OCID", value=os.getenv("OCI_TENANCY_OCID", ""), key="in_oci_tenancy",
            )
            oci_user = st.text_input(
                "User OCID", value=os.getenv("OCI_USER_OCID", ""), key="in_oci_user",
            )
            oci_fp = st.text_input(
                "Fingerprint", value=os.getenv("OCI_FINGERPRINT", ""), key="in_oci_fp",
            )
            default_region = os.getenv("OCI_REGION", "ap-mumbai-1")
            region_idx = OCI_REGIONS.index(default_region) if default_region in OCI_REGIONS else 0
            oci_region = st.selectbox("Region", OCI_REGIONS, index=region_idx, key="in_oci_region")

            key_mode = st.radio(
                "PEM Key Source", ["📁 File Path", "📤 Upload"],
                horizontal=True, key="in_oci_key_mode",
            )
            pem_content = None
            pem_path = None
            if key_mode == "📤 Upload":
                pem_file = st.file_uploader("Upload .pem", type=["pem"], key="in_oci_pem_upload")
                if pem_file:
                    pem_content = pem_file.read().decode("utf-8")
            else:
                pem_path = st.text_input(
                    "PEM File Path", value=os.getenv("OCI_PRIVATE_KEY_PATH", ""), key="in_oci_pem_path",
                )

            if st.button("🔗 Connect to OCI", key="btn_connect_oci", use_container_width=True):
                with st.spinner("Connecting to OCI..."):
                    try:
                        config = build_oci_config(
                            tenancy=oci_tenancy,
                            user=oci_user,
                            fingerprint=oci_fp,
                            region=oci_region,
                            key_file=pem_path,
                            key_content=pem_content,
                        )
                        client, namespace = connect_oci(config)
                        st.session_state.oci_connected = True
                        st.session_state.oci_client = client
                        st.session_state.oci_namespace = namespace
                        st.session_state.oci_tenancy_id = oci_tenancy
                        st.success(f"Connected! Namespace: {namespace}")
                        time.sleep(0.5)
                        st.rerun()
                    except Exception as e:
                        st.error(f"Connection failed: {e}")

    st.markdown('<hr class="section-divider">', unsafe_allow_html=True)

    # ────────────── AZURE CONNECTION ──────────────
    with st.expander("🔵 Microsoft Azure", expanded=not st.session_state.azure_connected):
        if st.session_state.azure_connected:
            st.markdown(
                '<span class="badge badge-connected">● Connected</span>',
                unsafe_allow_html=True,
            )
            st.caption(f"Subscription: `{st.session_state.azure_sub_id[:12]}...`")
            if st.button("Disconnect", key="disconnect_azure"):
                st.session_state.azure_connected = False
                st.session_state.azure_credential = None
                st.session_state.azure_mgmt_client = None
                st.session_state.blob_service_client = None
                st.rerun()
        else:
            st.markdown(
                '<span class="badge badge-disconnected">● Disconnected</span>',
                unsafe_allow_html=True,
            )
            az_tenant = st.text_input(
                "Tenant ID", value=os.getenv("AZURE_TENANT_ID", ""),
                type="password", key="in_az_tenant",
            )
            az_client = st.text_input(
                "Client ID", value=os.getenv("AZURE_CLIENT_ID", ""),
                type="password", key="in_az_client",
            )
            az_secret = st.text_input(
                "Client Secret", value=os.getenv("AZURE_CLIENT_SECRET", ""),
                type="password", key="in_az_secret",
            )
            az_sub = st.text_input(
                "Subscription ID", value=os.getenv("AZURE_SUBSCRIPTION_ID", ""),
                key="in_az_sub",
            )

            if st.button("🔗 Connect to Azure", key="btn_connect_azure", use_container_width=True):
                with st.spinner("Connecting to Azure..."):
                    try:
                        credential, mgmt_client = connect_azure(
                            tenant_id=az_tenant,
                            client_id=az_client,
                            client_secret=az_secret,
                            subscription_id=az_sub,
                        )
                        st.session_state.azure_connected = True
                        st.session_state.azure_credential = credential
                        st.session_state.azure_mgmt_client = mgmt_client
                        st.session_state.azure_sub_id = az_sub
                        st.success("Connected to Azure!")
                        time.sleep(0.5)
                        st.rerun()
                    except Exception as e:
                        st.error(f"Connection failed: {e}")

    st.markdown('<hr class="section-divider">', unsafe_allow_html=True)

    # ────────────── SETTINGS ──────────────
    with st.expander("⚙️ Transfer Settings"):
        delete_after = st.toggle("Delete from OCI after transfer", value=False, key="setting_delete")
        st.caption("⚠️ Irreversible — files will be removed from the source bucket.")


# ================================================================
#  MAIN AREA
# ================================================================
st.markdown('<h1 class="main-header">🌉 CloudBridge</h1>', unsafe_allow_html=True)
st.markdown('<p class="sub-header">Seamless data transfer from Oracle Cloud to Azure Blob Storage</p>', unsafe_allow_html=True)

# ── Pre-flight check ──
if not st.session_state.oci_connected or not st.session_state.azure_connected:
    # Show connection status cards
    col1, col2 = st.columns(2)
    with col1:
        status = "connected" if st.session_state.oci_connected else "disconnected"
        icon = "✅" if st.session_state.oci_connected else "⬜"
        st.markdown(f"""
        <div class="glass-card">
            <h3>{icon} Oracle Cloud (OCI)</h3>
            <span class="badge badge-{status}">● {"Connected" if st.session_state.oci_connected else "Not Connected"}</span>
        </div>
        """, unsafe_allow_html=True)
    with col2:
        status = "connected" if st.session_state.azure_connected else "disconnected"
        icon = "✅" if st.session_state.azure_connected else "⬜"
        st.markdown(f"""
        <div class="glass-card">
            <h3>{icon} Microsoft Azure</h3>
            <span class="badge badge-{status}">● {"Connected" if st.session_state.azure_connected else "Not Connected"}</span>
        </div>
        """, unsafe_allow_html=True)

    st.info("👈 Connect to **both** clouds from the sidebar to begin transferring data.")
    st.stop()


# ================================================================
#  STEP 1 — SELECT OCI SOURCE
# ================================================================
st.markdown('<span class="step-label">Step 1</span>', unsafe_allow_html=True)
st.markdown("### 📦 Select Source — OCI Bucket")

try:
    buckets = list_buckets(
        st.session_state.oci_client,
        st.session_state.oci_namespace,
        st.session_state.oci_tenancy_id,
    )
    bucket_names = [b.name for b in buckets]
except Exception as e:
    st.error(f"Failed to list OCI buckets: {e}")
    st.stop()

if not bucket_names:
    st.warning("No buckets found in your OCI tenancy.")
    st.stop()

selected_bucket = st.selectbox(
    "OCI Bucket",
    bucket_names,
    key="sel_oci_bucket",
    help="Select the source bucket containing the objects you want to transfer.",
)

# List objects in selected bucket
with st.spinner(f"Loading objects from `{selected_bucket}`..."):
    try:
        oci_objects = list_objects(
            st.session_state.oci_client,
            st.session_state.oci_namespace,
            selected_bucket,
        )
    except Exception as e:
        st.error(f"Failed to list objects: {e}")
        st.stop()

if not oci_objects:
    st.warning(f"Bucket `{selected_bucket}` is empty. Nothing to transfer.")
    st.stop()


# ================================================================
#  STEP 2 — SELECT AZURE DESTINATION
# ================================================================
st.markdown('<hr class="section-divider">', unsafe_allow_html=True)
st.markdown('<span class="step-label">Step 2</span>', unsafe_allow_html=True)
st.markdown("### 🏢 Select Destination — Azure Storage")

col_a, col_b = st.columns(2)

# Storage accounts
try:
    accounts = list_storage_accounts(st.session_state.azure_mgmt_client)
    account_names = [a.name for a in accounts]
except Exception as e:
    st.error(f"Failed to list storage accounts: {e}")
    st.stop()

if not account_names:
    st.warning("No storage accounts found in your Azure subscription.")
    st.stop()

with col_a:
    selected_account = st.selectbox("Storage Account", account_names, key="sel_az_account")

# Get blob service client for selected account
blob_svc = get_blob_service_client(st.session_state.azure_credential, selected_account)

# Containers
try:
    containers = list_containers(blob_svc)
    container_names = [c["name"] for c in containers]
except Exception as e:
    st.error(f"Failed to list containers: {e}")
    st.stop()

with col_b:
    container_options = container_names + ["➕ Create New Container"]
    selected_container = st.selectbox("Container", container_options, key="sel_az_container")

# Handle new container creation
if selected_container == "➕ Create New Container":
    new_name = st.text_input(
        "New Container Name",
        placeholder="my-new-container",
        key="in_new_container",
    )
    if new_name:
        if st.button("Create Container", key="btn_create_container"):
            with st.spinner("Creating container..."):
                try:
                    create_container(blob_svc, new_name.strip().lower())
                    st.success(f"Container `{new_name}` created!")
                    time.sleep(0.5)
                    st.rerun()
                except Exception as e:
                    st.error(f"Failed: {e}")
        st.stop()
    else:
        st.stop()


# ================================================================
#  STEP 3 — FILE SELECTION
# ================================================================
st.markdown('<hr class="section-divider">', unsafe_allow_html=True)
st.markdown('<span class="step-label">Step 3</span>', unsafe_allow_html=True)
st.markdown("### 📋 Select Files to Transfer")

# Build dataframe for file selection
file_data = []
for obj in oci_objects:
    size_val = getattr(obj, "size", None) or 0
    if size_val >= 1024 * 1024:
        size_str = f"{size_val / (1024*1024):.1f} MB"
    elif size_val >= 1024:
        size_str = f"{size_val / 1024:.1f} KB"
    else:
        size_str = f"{size_val} B"
    modified = getattr(obj, "time_modified", None)
    mod_str = modified.strftime("%Y-%m-%d %H:%M") if modified else "—"
    file_data.append({
        "Select": True,
        "File Name": obj.name,
        "Size": size_str,
        "Modified": mod_str,
    })

df = pd.DataFrame(file_data)

# Select all / deselect all
col_sel1, col_sel2, col_sel3 = st.columns([1, 1, 4])
with col_sel1:
    if st.button("✅ Select All", key="btn_select_all"):
        st.session_state["file_editor_changed"] = True
with col_sel2:
    if st.button("⬜ Deselect All", key="btn_deselect_all"):
        st.session_state["file_editor_changed"] = True

edited_df = st.data_editor(
    df,
    column_config={
        "Select": st.column_config.CheckboxColumn("Select", default=True),
        "File Name": st.column_config.TextColumn("File Name", width="large"),
        "Size": st.column_config.TextColumn("Size", width="small"),
        "Modified": st.column_config.TextColumn("Modified", width="medium"),
    },
    disabled=["File Name", "Size", "Modified"],
    hide_index=True,
    use_container_width=True,
    key="file_editor",
)

selected_file_names = edited_df[edited_df["Select"]]["File Name"].tolist()
selected_objects = [o for o in oci_objects if o.name in selected_file_names]

total_size = sum(getattr(o, "size", 0) or 0 for o in selected_objects)
if total_size >= 1024 * 1024:
    total_str = f"{total_size / (1024*1024):.1f} MB"
elif total_size >= 1024:
    total_str = f"{total_size / 1024:.1f} KB"
else:
    total_str = f"{total_size} B"

st.caption(f"📊 **{len(selected_objects)}** of {len(oci_objects)} files selected — **{total_str}** total")

if not selected_objects:
    st.warning("Select at least one file to transfer.")
    st.stop()


# ================================================================
#  STEP 4 — REVIEW & TRANSFER
# ================================================================
st.markdown('<hr class="section-divider">', unsafe_allow_html=True)
st.markdown('<span class="step-label">Step 4</span>', unsafe_allow_html=True)
st.markdown("### 🚀 Review & Transfer")

# Summary card
st.markdown(f"""
<div class="glass-card">
    <table style="width:100%; color:#E2E8F0;">
        <tr>
            <td><strong>Source</strong></td>
            <td>OCI / {st.session_state.oci_namespace} / <code>{selected_bucket}</code></td>
        </tr>
        <tr>
            <td><strong>Destination</strong></td>
            <td>Azure / <code>{selected_account}</code> / <code>{selected_container}</code></td>
        </tr>
        <tr>
            <td><strong>Files</strong></td>
            <td>{len(selected_objects)} file(s) — {total_str}</td>
        </tr>
        <tr>
            <td><strong>Delete from OCI</strong></td>
            <td>{"⚠️ Yes" if st.session_state.get("setting_delete") else "No"}</td>
        </tr>
    </table>
</div>
""", unsafe_allow_html=True)

# Transfer button
if st.button("🚀 Start Transfer", key="btn_transfer", type="primary", use_container_width=True):
    container_client = blob_svc.get_container_client(selected_container)
    delete_flag = st.session_state.get("setting_delete", False)

    stats = {"transferred": 0, "skipped": 0, "failed": 0}
    total_bytes = 0
    log_entries = []
    start_time = datetime.utcnow()

    progress_bar = st.progress(0, text="Preparing transfer...")
    log_placeholder = st.empty()

    for i, obj in enumerate(selected_objects):
        progress = (i + 1) / len(selected_objects)
        progress_bar.progress(progress, text=f"Transferring {i+1}/{len(selected_objects)}: {obj.name}")

        result, message, size = transfer_single_object(
            oci_client=st.session_state.oci_client,
            container_client=container_client,
            namespace=st.session_state.oci_namespace,
            bucket_name=selected_bucket,
            obj=obj,
            delete_after=delete_flag,
        )
        stats[result] += 1
        total_bytes += size

        icon = {"transferred": "✅", "skipped": "⏭️", "failed": "❌"}[result]
        color = {"transferred": "#10B981", "skipped": "#F59E0B", "failed": "#EF4444"}[result]
        timestamp = datetime.utcnow().strftime("%H:%M:%S")
        log_entries.append(
            f'<div class="log-entry" style="color:{color}">'
            f'<span style="color:#64748B">[{timestamp}]</span> {icon} {message}</div>'
        )
        log_placeholder.markdown(
            f'<div class="log-area">{"".join(log_entries)}</div>',
            unsafe_allow_html=True,
        )

    elapsed = (datetime.utcnow() - start_time).total_seconds()
    progress_bar.progress(1.0, text="Transfer complete!")

    # ── Summary metrics ──
    st.markdown('<hr class="section-divider">', unsafe_allow_html=True)
    st.markdown('<span class="step-label">Summary</span>', unsafe_allow_html=True)

    m1, m2, m3, m4 = st.columns(4)
    with m1:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-value" style="color:#10B981">{ stats["transferred"] }</div>
            <div class="metric-label">Transferred</div>
        </div>""", unsafe_allow_html=True)
    with m2:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-value" style="color:#F59E0B">{ stats["skipped"] }</div>
            <div class="metric-label">Skipped</div>
        </div>""", unsafe_allow_html=True)
    with m3:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-value" style="color:#EF4444">{ stats["failed"] }</div>
            <div class="metric-label">Failed</div>
        </div>""", unsafe_allow_html=True)
    with m4:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-value" style="color:#6C63FF">{elapsed:.1f}s</div>
            <div class="metric-label">Duration</div>
        </div>""", unsafe_allow_html=True)

    if stats["failed"] > 0:
        st.warning("⚠️ Some files failed to transfer. Check the log above for details.")
    elif stats["transferred"] > 0:
        st.success("🎉 All files transferred successfully!")
    else:
        st.info("All files were already up-to-date — nothing new to transfer.")

    # Save log to session state for persistence
    st.session_state.transfer_stats = stats
    st.session_state.transfer_log_entries = log_entries
    st.session_state.transfer_complete = True


# ── Show previous transfer results if available ──
elif st.session_state.transfer_complete and st.session_state.transfer_log_entries:
    st.markdown("#### 📄 Last Transfer Log")
    st.markdown(
        f'<div class="log-area">{"".join(st.session_state.transfer_log_entries)}</div>',
        unsafe_allow_html=True,
    )
    stats = st.session_state.transfer_stats
    if stats:
        m1, m2, m3 = st.columns(3)
        with m1:
            st.metric("✅ Transferred", stats["transferred"])
        with m2:
            st.metric("⏭️ Skipped", stats["skipped"])
        with m3:
            st.metric("❌ Failed", stats["failed"])
