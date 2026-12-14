import json
from typing import Any

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import requests
import streamlit as st


# ================================================================
# SupplyMind AI — Executive Control Tower
# Streamlit frontend for the existing FastAPI + LangGraph backend.
#
# API contract:
#   POST /api/workflows/run                    {"user_query": "..."}
#   GET  /api/workflows/{thread_id}
#   GET  /api/workflows/{thread_id}/approval
#   POST /api/workflows/{thread_id}/approval   ApprovalDecision
# ================================================================

st.set_page_config(
    page_title="SupplyMind AI | Control Tower",
    page_icon="📦",
    layout="wide",
    initial_sidebar_state="expanded",
)

DEFAULT_API_URL = "http://127.0.0.1:8000"
NAV_ITEMS = [
    "Executive Dashboard",
    "AI Supply Chain Assistant",
    "Workflow Monitor",
    "Inventory Intelligence",
    "Supplier Intelligence",
    "Procurement & Approvals",
    "Raw Workflow Data",
]


# ----------------------------- State -----------------------------

def init_state():
    defaults = {
        "api_url": DEFAULT_API_URL,
        "thread_id": "",
        "workflow_response": None,
        "workflow_status_response": None,
        "approval_response": None,
        "page": "Executive Dashboard",
        "last_error": "",
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


init_state()


# ------------------------------ API ------------------------------

def api_request(method: str, path: str, **kwargs) -> Any:
    base = st.session_state.api_url.rstrip("/")
    try:
        response = requests.request(
            method, f"{base}{path}", timeout=120, **kwargs
        )
        try:
            payload = response.json()
        except ValueError:
            payload = {"detail": response.text}
        if not response.ok:
            detail = payload.get("detail", payload) if isinstance(payload, dict) else payload
            raise RuntimeError(f"FastAPI returned {response.status_code}: {detail}")
        return payload
    except requests.RequestException as exc:
        raise RuntimeError(
            f"Cannot connect to FastAPI at {base}. Start the backend and verify the API URL. "
            f"Details: {exc}"
        ) from exc


def start_workflow(user_query: str):
    payload = api_request(
        "POST", "/api/workflows/run", json={"user_query": user_query}
    )
    thread_id = payload.get("thread_id")
    if not thread_id:
        raise RuntimeError(f"Workflow response did not contain thread_id: {payload}")
    st.session_state.thread_id = thread_id
    st.session_state.workflow_response = payload
    st.session_state.workflow_status_response = payload
    st.session_state.approval_response = None
    return payload


def refresh_workflow():
    if not st.session_state.thread_id:
        raise RuntimeError("There is no active workflow.")
    payload = api_request(
        "GET", f"/api/workflows/{st.session_state.thread_id}"
    )
    st.session_state.workflow_status_response = payload
    return payload


def refresh_approval():
    if not st.session_state.thread_id:
        raise RuntimeError("There is no active workflow.")
    payload = api_request(
        "GET", f"/api/workflows/{st.session_state.thread_id}/approval"
    )
    st.session_state.approval_response = payload
    return payload


def submit_approval(decision: str, reviewer: str, comments: str, quantities: dict):
    payload = {
        "decision": decision,
        "reviewer": reviewer,
        "comments": comments,
        "modified_quantities": quantities if decision == "MODIFY" else {},
    }
    response = api_request(
        "POST",
        f"/api/workflows/{st.session_state.thread_id}/approval",
        json=payload,
    )
    st.session_state.workflow_response = response
    st.session_state.workflow_status_response = response
    st.session_state.approval_response = None
    return response


# -------------------------- Data helpers -------------------------

def unwrap_result(payload: Any) -> dict:
    """Unwrap known API response envelopes without assuming one shape."""
    if not isinstance(payload, dict):
        return {}
    current = payload
    for _ in range(3):
        nested = current.get("result") if isinstance(current, dict) else None
        if isinstance(nested, dict):
            # A workflow-state dict can itself contain a result key.
            current = nested
        else:
            break
    return current if isinstance(current, dict) else {}


def current_payload() -> dict:
    return (
        st.session_state.workflow_status_response
        or st.session_state.workflow_response
        or {}
    )


def extract_pending_interrupts(payload: dict) -> list:
    if not isinstance(payload, dict):
        return []
    candidates = [payload]
    current = payload.get("result")
    for _ in range(3):
        if isinstance(current, dict):
            candidates.append(current)
            current = current.get("result")
        else:
            break
    for candidate in candidates:
        items = candidate.get("pending_interrupts")
        if isinstance(items, list) and items:
            return items
    return []


def parse_tool_result_items(items) -> list:
    """Support both legacy JSON-string tool results and newer dict results."""
    parsed = []
    for item in items or []:
        value = item
        if isinstance(item, str):
            try:
                value = json.loads(item)
            except json.JSONDecodeError:
                continue
        if isinstance(value, dict) and "result" in value:
            inner = value["result"]
            if isinstance(inner, str):
                try:
                    inner = json.loads(inner)
                except json.JSONDecodeError:
                    pass
            value = inner
        if isinstance(value, list):
            parsed.extend(row for row in value if isinstance(row, dict))
        elif isinstance(value, dict):
            parsed.append(value)
    return parsed


def find_summary(tool_results: list, expected_key: str) -> dict:
    for item in parse_tool_result_items(tool_results):
        if expected_key in item:
            return item
    return {}


def money(value, currency="INR"):
    if not isinstance(value, (int, float)):
        return "—"
    symbol = "₹" if currency == "INR" else f"{currency} "
    return f"{symbol}{value:,.0f}"


def show_error(exc: Exception):
    st.session_state.last_error = str(exc)
    st.error(str(exc))


# ------------------------------ Theme ----------------------------

st.markdown(
    """
    <style>
    /* Remove the unused Streamlit chrome that created the large blank strip. */
    [data-testid="stHeader"] {display: none !important; height: 0 !important;}
    [data-testid="stToolbar"] {display: none !important;}
    [data-testid="stDecoration"] {display: none !important;}
    #MainMenu, footer {visibility: hidden !important; height: 0 !important;}

    :root {
        --sm-bg: #07111f;
        --sm-panel: #101e31;
        --sm-panel-2: #14263d;
        --sm-border: rgba(148, 163, 184, .17);
        --sm-text: #edf4ff;
        --sm-muted: #93a7c2;
        --sm-cyan: #36d6d0;
        --sm-blue: #5b9cff;
        --sm-green: #39d98a;
        --sm-amber: #ffbd5c;
        --sm-red: #ff6b78;
    }

    .stApp {
        background:
            radial-gradient(ellipse at 80% 0%, rgba(40, 110, 160, .18), transparent 34%),
            linear-gradient(145deg, #07111f 0%, #0a1424 55%, #0b1728 100%);
        color: var(--sm-text);
    }
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0c192b 0%, #101f34 100%);
        border-right: 1px solid var(--sm-border);
    }
    [data-testid="stMainBlockContainer"] {
        padding-top: .65rem !important;
        padding-bottom: 2rem !important;
        max-width: 1600px;
    }
    .block-container {padding-top: .65rem !important;}
    h1, h2, h3, h4 {color: #f4f8ff !important; letter-spacing: -.025em;}
    p, label, span {color: inherit;}
    .sm-brand {
        font-size: 1.25rem; font-weight: 800; letter-spacing: -.03em;
        color: #f4f8ff; margin: .15rem 0 .1rem 0;
    }
    .sm-brand-sub {font-size: .78rem; color: #8ea4c1; margin-bottom: 1rem;}
    .sm-hero {
        position: relative; overflow: hidden;
        border: 1px solid rgba(87, 170, 220, .25);
        border-radius: 22px; padding: 27px 30px;
        background:
          radial-gradient(circle at 86% 10%, rgba(54,214,208,.22), transparent 27%),
          linear-gradient(115deg, #132b47 0%, #10223a 48%, #102d3d 100%);
        box-shadow: 0 16px 45px rgba(0,0,0,.20);
        margin-bottom: 1.15rem;
    }
    .sm-eyebrow {
        color: #68e5dc; text-transform: uppercase; font-size: .72rem;
        font-weight: 800; letter-spacing: .16em; margin-bottom: .55rem;
    }
    .sm-hero-title {
        color: #f7fbff; font-size: 2.15rem; line-height: 1.12;
        font-weight: 850; letter-spacing: -.045em; margin: 0 0 .55rem 0;
    }
    .sm-hero-copy {color: #b7c9de; font-size: .95rem; max-width: 720px;}
    .sm-hero-chip {
        display: inline-block; margin-top: 1rem; margin-right: .45rem;
        padding: .35rem .7rem; border-radius: 999px;
        background: rgba(54,214,208,.10); border: 1px solid rgba(54,214,208,.25);
        color: #a9f4ee; font-size: .72rem; font-weight: 700;
    }
    .sm-section-kicker {
        color: #6bded8; text-transform: uppercase; font-size: .68rem;
        font-weight: 800; letter-spacing: .14em; margin: .25rem 0 .35rem 0;
    }
    .sm-section-title {
        color: #f1f6ff; font-size: 1.22rem; font-weight: 800;
        letter-spacing: -.025em; margin-bottom: .75rem;
    }
    .sm-card {
        background: linear-gradient(150deg, rgba(21,39,62,.98), rgba(14,28,46,.98));
        border: 1px solid var(--sm-border); border-radius: 16px;
        padding: 16px 17px; min-height: 120px;
        box-shadow: 0 8px 24px rgba(0,0,0,.12);
    }
    .sm-card-label {
        color: #9db1cb; font-size: .76rem; font-weight: 650;
        letter-spacing: .015em;
    }
    .sm-card-value {
        color: #f7fbff; font-size: 1.85rem; font-weight: 850;
        letter-spacing: -.045em; margin-top: .35rem; line-height: 1.1;
    }
    .sm-card-foot {color: #8298b4; font-size: .7rem; margin-top: .5rem;}
    .sm-dot {
        display:inline-block; width:8px; height:8px; border-radius:50%;
        background:#39d98a; margin-right:7px; box-shadow:0 0 12px rgba(57,217,138,.6);
    }
    .sm-panel {
        background: linear-gradient(150deg, rgba(17,32,52,.97), rgba(12,25,42,.97));
        border: 1px solid var(--sm-border); border-radius: 18px;
        padding: 17px 18px; height: 100%;
    }
    .sm-panel-title {font-size: 1rem; font-weight: 800; color:#edf5ff; margin-bottom:.2rem;}
    .sm-panel-sub {font-size:.75rem; color:#8fa5c0; margin-bottom:.75rem;}
    .sm-agent {
        border:1px solid var(--sm-border); border-radius:13px;
        background:rgba(19,37,59,.82); padding:12px 13px; min-height:88px;
    }
    .sm-agent-name {font-size:.8rem; font-weight:750; color:#e9f2ff;}
    .sm-agent-status {font-size:.72rem; color:#91a8c4; margin-top:.35rem;}
    .sm-status {
        display:inline-block; border-radius:999px; padding:3px 8px;
        font-size:.66rem; font-weight:800; letter-spacing:.04em;
        background:rgba(54,214,208,.12); color:#75e8df;
        border:1px solid rgba(54,214,208,.22);
    }
    .sm-status-warn {background:rgba(255,189,92,.12); color:#ffd18a; border-color:rgba(255,189,92,.24);}
    .sm-status-bad {background:rgba(255,107,120,.12); color:#ff9aa4; border-color:rgba(255,107,120,.24);}
    .sm-callout {
        border:1px solid rgba(91,156,255,.25); background:rgba(39,91,150,.13);
        border-radius:14px; padding:13px 15px; color:#b8d2f3; font-size:.82rem;
    }
    .stButton > button {
        border-radius: 10px; border: 1px solid rgba(115,160,210,.22);
        font-weight: 700; min-height: 2.55rem;
    }
    .stButton > button[kind="primary"] {
        background: linear-gradient(100deg, #087f91, #2563b8);
        border: 0; color: white;
    }
    div[data-testid="stMetric"] {
        background: linear-gradient(150deg, #152942, #102037);
        border: 1px solid var(--sm-border); border-radius: 15px;
        padding: 13px 15px;
    }
    div[data-testid="stMetricLabel"] {color:#9eb2cb;}
    div[data-testid="stMetricValue"] {color:#f5f9ff;}
    div[data-testid="stDataFrame"] {
        border:1px solid var(--sm-border); border-radius:12px; overflow:hidden;
    }
    [data-testid="stTextArea"] textarea, [data-testid="stTextInput"] input {
        background:#0d1b2d; border-color:#29405c; border-radius:10px;
    }
    [data-testid="stSelectbox"] > div {background:#10223a;}
    hr {border-color:rgba(148,163,184,.14);}
    </style>
    """,
    unsafe_allow_html=True,
)


# ----------------------------- Sidebar ---------------------------

with st.sidebar:
    st.markdown('<div class="sm-brand">📦 SupplyMind AI</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="sm-brand-sub">AUTONOMOUS SUPPLY CHAIN CONTROL TOWER</div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<span class="sm-status"><span class="sm-dot"></span> WORKSPACE</span>',
        unsafe_allow_html=True,
    )
    st.write("")
    st.session_state.api_url = st.text_input(
        "Backend API",
        value=st.session_state.api_url,
        help="FastAPI base URL. Default: http://127.0.0.1:8000",
    )
    st.markdown("#### Workspace")
    st.session_state.page = st.radio(
        "Navigate",
        NAV_ITEMS,
        index=NAV_ITEMS.index(st.session_state.page)
        if st.session_state.page in NAV_ITEMS else 0,
        label_visibility="collapsed",
    )
    st.divider()
    st.markdown("#### Active workflow")
    if st.session_state.thread_id:
        st.caption("THREAD ID")
        st.code(st.session_state.thread_id, language=None)
        col_r, col_c = st.columns(2)
        with col_r:
            if st.button("↻ Refresh", width="stretch"):
                try:
                    refresh_workflow()
                    st.toast("Workflow refreshed.")
                except Exception as exc:
                    show_error(exc)
        with col_c:
            if st.button("Clear", width="stretch"):
                for key in (
                    "thread_id", "workflow_response", "workflow_status_response",
                    "approval_response", "last_error"
                ):
                    st.session_state[key] = "" if key == "thread_id" else None
                st.rerun()
    else:
        st.caption("No workflow selected yet.")
    st.divider()
    st.caption("DEMO ENVIRONMENT")
    st.caption("Synthetic data • Human approval • Simulated execution")


# ------------------------- Shared workflow data ------------------

payload = current_payload()
result = unwrap_result(payload)
thread_id = st.session_state.thread_id
workflow_status = payload.get("workflow_status", "NOT_STARTED") if isinstance(payload, dict) else "NOT_STARTED"
approval_status = payload.get("approval_status", "—") if isinstance(payload, dict) else "—"
pending_interrupts = extract_pending_interrupts(payload)

po = result.get("purchase_order_draft", {}) if isinstance(result, dict) else {}
if not po and isinstance(payload, dict):
    outer = payload.get("result", {})
    if isinstance(outer, dict):
        po = outer.get("purchase_order_draft", {}) or {}

inventory = result.get("inventory_analysis", {}) if isinstance(result, dict) else {}
supplier = result.get("supplier_analysis", {}) if isinstance(result, dict) else {}
risk = result.get("risk_analysis", {}) if isinstance(result, dict) else {}
procurement = result.get("procurement_analysis", {}) if isinstance(result, dict) else {}
optimization = procurement.get("optimization_result", {}) if isinstance(procurement, dict) else {}
recommendations = optimization.get("recommendations", []) if isinstance(optimization, dict) else []
if not recommendations and isinstance(procurement, dict):
    recommendations = procurement.get("recommendations", []) or []

inv_summary = find_summary(
    inventory.get("tool_results", []) if isinstance(inventory, dict) else [],
    "total_products",
)
supplier_summary = find_summary(
    supplier.get("tool_results", []) if isinstance(supplier, dict) else [],
    "total_suppliers",
)


# ---------------------------- UI helpers -------------------------

def page_heading(title: str, subtitle: str, eyebrow="SUPPLYMIND INTELLIGENCE"):
    st.markdown(
        f"""
        <div class="sm-hero">
          <div class="sm-eyebrow">{eyebrow}</div>
          <div class="sm-hero-title">{title}</div>
          <div class="sm-hero-copy">{subtitle}</div>
          <span class="sm-hero-chip">● AI-POWERED OPERATIONS</span>
          <span class="sm-hero-chip">● REAL-TIME WORKFLOW STATE</span>
          <span class="sm-hero-chip">● HUMAN-IN-THE-LOOP CONTROL</span>
        </div>
        """,
        unsafe_allow_html=True,
    )


def section(title: str, subtitle: str = ""):
    st.markdown(
        f'<div class="sm-section-kicker">INTELLIGENCE OVERVIEW</div>'
        f'<div class="sm-section-title">{title}</div>'
        + (f'<div class="sm-panel-sub">{subtitle}</div>' if subtitle else ""),
        unsafe_allow_html=True,
    )


def html_metric(label, value, foot, accent="#36d6d0"):
    st.markdown(
        f"""
        <div class="sm-card" style="border-top:2px solid {accent};">
          <div class="sm-card-label">{label}</div>
          <div class="sm-card-value">{value}</div>
          <div class="sm-card-foot">{foot}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def agent_card(name, data):
    if not isinstance(data, dict) or not data:
        status, tools, message, css = "WAITING", "—", "No output received yet", "sm-status-warn"
    else:
        status = str(data.get("status", "RECEIVED")).upper()
        tools = data.get("tools_called", "—")
        message = "Output received"
        css = "sm-status" if status in ("SUCCESS", "COMPLETED") else (
            "sm-status-bad" if status in ("FAILED", "ERROR") else "sm-status-warn"
        )
    st.markdown(
        f"""
        <div class="sm-agent">
          <div class="sm-agent-name">{name}</div>
          <div style="margin-top:8px"><span class="{css}">{status}</span></div>
          <div class="sm-agent-status">{message} · Tools: {tools}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def chart_layout(fig, height=300):
    fig.update_layout(
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#dce8f7", family="Inter, sans-serif"),
        margin=dict(l=8, r=8, t=35, b=8),
        legend=dict(bgcolor="rgba(0,0,0,0)"),
    )
    fig.update_xaxes(gridcolor="rgba(148,163,184,.10)", zerolinecolor="rgba(148,163,184,.10)")
    fig.update_yaxes(gridcolor="rgba(148,163,184,.10)", zerolinecolor="rgba(148,163,184,.10)")
    return fig


# ------------------------ Executive dashboard --------------------

def render_dashboard():
    page_heading(
        "Supply chain command center",
        "A unified operational view of demand, inventory exposure, supplier health and procurement decisions.",
        "EXECUTIVE DASHBOARD",
    )

    if not thread_id:
        st.markdown(
            '<div class="sm-callout">Your control tower is ready. Start a workflow in the AI Supply Chain Assistant to populate live operational metrics, agent intelligence and procurement recommendations.</div>',
            unsafe_allow_html=True,
        )

    critical = inv_summary.get("critical_products")
    replenishment = inv_summary.get("products_requiring_replenishment")
    total_products = inv_summary.get("total_products")
    total_suppliers = supplier_summary.get("total_suppliers")

    spend = optimization.get("total_estimated_cost", po.get("total_amount", 0) if po else 0)
    budget_remaining = optimization.get("remaining_budget")
    selected_count = optimization.get("selected_products_count", len(recommendations))
    budget_limit = optimization.get("budget", po.get("budget_limit") if po else None)

    section("Operational snapshot", "Key indicators from the latest workflow response.")
    k1, k2, k3, k4 = st.columns(4, gap="medium")
    with k1:
        html_metric("PRODUCTS MONITORED", f"{total_products:,}" if isinstance(total_products, int) else "—", "Inventory master coverage", "#5b9cff")
    with k2:
        html_metric("CRITICAL PRODUCTS", f"{critical:,}" if isinstance(critical, int) else "—", "Require priority attention", "#ff6b78")
    with k3:
        html_metric("REPLENISHMENT REQUIRED", f"{replenishment:,}" if isinstance(replenishment, int) else "—", "Below replenishment threshold", "#ffbd5c")
    with k4:
        html_metric("SUPPLIERS TRACKED", f"{total_suppliers:,}" if isinstance(total_suppliers, int) else "—", "Supplier intelligence records", "#36d6d0")

    st.write("")
    k5, k6, k7, k8 = st.columns(4, gap="medium")
    with k5:
        html_metric("PROCUREMENT VALUE", money(spend), "Optimized purchase order value", "#36d6d0")
    with k6:
        html_metric("BUDGET REMAINING", money(budget_remaining) if budget_remaining is not None else "—", "Unallocated procurement budget", "#39d98a")
    with k7:
        html_metric("SELECTED LINES", str(selected_count if selected_count is not None else "—"), "Optimizer-selected product lines", "#5b9cff")
    with k8:
        status_color = "#39d98a" if workflow_status == "COMPLETED" else "#ffbd5c"
        html_metric("WORKFLOW STATUS", str(workflow_status).replace("_", " "), f"Approval: {approval_status}", status_color)

    st.write("")
    left, right = st.columns([1.08, 1], gap="large")

    with left:
        with st.container(border=True):
            section("Inventory exposure", "Replenishment pressure across the monitored product catalog.")
            if isinstance(total_products, int) and isinstance(replenishment, int):
                healthy = max(total_products - replenishment, 0)
                inv_df = pd.DataFrame({
                    "Inventory state": ["Replenishment required", "No replenishment flagged"],
                    "Products": [replenishment, healthy],
                })
                fig = px.pie(
                    inv_df, names="Inventory state", values="Products",
                    hole=.70, color_discrete_sequence=["#ffbd5c", "#36d6d0"],
                )
                fig.update_traces(textposition="outside", textinfo="label+percent")
                fig.update_layout(showlegend=False, annotations=[
                    dict(text=f"<b>{total_products}</b><br><span style='font-size:11px'>products</span>",
                         x=.5, y=.5, showarrow=False, font=dict(size=20, color="#f4f8ff"))
                ])
                st.plotly_chart(chart_layout(fig, 310), width="stretch")
            else:
                st.info("Run a workflow to load inventory metrics.")

    with right:
        with st.container(border=True):
            section("Procurement allocation", "Actual optimizer output from the active workflow.")
            if isinstance(spend, (int, float)) and spend > 0:
                if isinstance(budget_limit, (int, float)) and budget_limit > 0:
                    pct = min(spend / budget_limit * 100, 100)
                    gauge = go.Figure(go.Indicator(
                        mode="gauge+number",
                        value=pct,
                        number={"suffix": "%", "font": {"size": 34, "color": "#f4f8ff"}},
                        title={"text": "Budget utilization", "font": {"size": 14, "color": "#9eb2cb"}},
                        gauge={
                            "axis": {"range": [0, 100], "tickcolor": "#8da2bd"},
                            "bar": {"color": "#36d6d0"},
                            "bgcolor": "#152942",
                            "borderwidth": 0,
                            "steps": [
                                {"range": [0, 70], "color": "#18334a"},
                                {"range": [70, 90], "color": "#4b3b25"},
                                {"range": [90, 100], "color": "#4a2732"},
                            ],
                        },
                    ))
                    st.plotly_chart(chart_layout(gauge, 260), width="stretch")
                    st.caption(f"{money(spend)} committed from {money(budget_limit)} budget.")
                else:
                    st.metric("Optimized procurement value", money(spend))
            else:
                st.info("Procurement allocation will appear after the optimizer returns a result.")

    st.write("")
    section("Agent operations", "Execution status reported by the LangGraph workflow.")
    agent_cols = st.columns(5, gap="small")
    agents = [
        ("Demand intelligence", result.get("demand_analysis", {})),
        ("Inventory intelligence", inventory),
        ("Supplier intelligence", supplier),
        ("Risk intelligence", risk),
        ("Procurement optimizer", procurement),
    ]
    for col, (name, data) in zip(agent_cols, agents):
        with col:
            agent_card(name, data)

    st.write("")
    section("Procurement recommendations", "Product-level selections returned by the optimizer.")
    if recommendations:
        rec_df = pd.DataFrame(recommendations)
        visible = [
            col for col in [
                "product_id", "product_name", "supplier_id", "inventory_status",
                "recommended_quantity", "unit_cost", "estimated_cost",
                "fulfillment_percentage",
            ] if col in rec_df.columns
        ]
        st.dataframe(rec_df[visible] if visible else rec_df, width="stretch", hide_index=True)
    elif po and po.get("lines"):
        st.dataframe(pd.DataFrame(po["lines"]), width="stretch", hide_index=True)
    else:
        st.info("No optimizer recommendations are available yet.")

    st.write("")
    section("Latest workflow", "Current thread and human approval state.")
    if thread_id:
        a, b, c = st.columns([1.5, 1, 1])
        a.markdown(f"**Thread ID**  \n`{thread_id}`")
        b.metric("Workflow", workflow_status)
        c.metric("Approval", approval_status)
        if workflow_status == "WAITING_FOR_APPROVAL" or pending_interrupts:
            st.warning("The workflow is paused. Open Procurement & Approvals to review the purchase order.")
        elif workflow_status == "COMPLETED":
            st.success("The latest workflow has completed.")
        if po:
            st.caption(
                f"Purchase order: {po.get('purchase_order_id', '—')} · "
                f"Value: {money(po.get('total_amount', 0), po.get('currency', 'INR'))}"
            )
    else:
        st.caption("No workflow has been submitted in this session.")


# ------------------------- AI assistant --------------------------

def render_assistant():
    page_heading(
        "AI supply chain assistant",
        "Ask operational questions in natural language. The request is routed through FastAPI into your LangGraph multi-agent workflow.",
        "NATURAL LANGUAGE OPERATIONS",
    )
    with st.container(border=True):
        st.markdown("#### Create an analysis workflow")
        prompt = st.text_area(
            "Supply chain request",
            value=(
                "Perform a complete supply chain analysis. Analyze demand trends, "
                "identify products with critical inventory shortages, evaluate supplier "
                "reliability and quality, assess supply chain risks, and optimize "
                "procurement within a budget of 50000 INR. Prepare a purchase order "
                "for human approval."
            ),
            height=150,
            key="assistant_prompt",
        )
        if st.button("▶  Run SupplyMind workflow", type="primary", width="stretch"):
            if not prompt.strip():
                st.warning("Enter a request before starting the workflow.")
            else:
                with st.spinner("Submitting request to FastAPI and running the LangGraph workflow..."):
                    try:
                        response = start_workflow(prompt.strip())
                        st.success("Workflow submitted. The response is shown below.")
                        st.json(response)
                    except Exception as exc:
                        show_error(exc)

    if thread_id:
        st.write("")
        section("Active workflow", "Refresh the backend checkpoint to retrieve the latest state.")
        st.code(thread_id, language=None)
        if st.button("↻ Refresh workflow status", type="primary"):
            try:
                st.json(refresh_workflow())
            except Exception as exc:
                show_error(exc)


# --------------------------- Monitor -----------------------------

def render_workflow_monitor():
    page_heading(
        "Workflow monitor",
        "Inspect the active LangGraph run, agent outputs, pending interrupts and execution state.",
        "ORCHESTRATION OBSERVABILITY",
    )
    if not thread_id:
        st.info("Start a workflow from the AI Supply Chain Assistant first.")
        return

    st.markdown(f"**Thread:** `{thread_id}`")
    if st.button("↻ Fetch latest backend status", type="primary"):
        try:
            refresh_workflow()
            st.success("Workflow state refreshed.")
            st.rerun()
        except Exception as exc:
            show_error(exc)

    current = current_payload()
    m1, m2 = st.columns(2)
    m1.metric("Workflow status", current.get("workflow_status", "UNKNOWN"))
    m2.metric("Approval status", current.get("approval_status", "UNKNOWN"))

    section("Agent execution map")
    cols = st.columns(5, gap="small")
    for col, (name, data) in zip(cols, [
        ("Demand", result.get("demand_analysis", {})),
        ("Inventory", inventory),
        ("Supplier", supplier),
        ("Risk", risk),
        ("Procurement", procurement),
    ]):
        with col:
            agent_card(name, data)

    if pending_interrupts:
        st.warning(f"{len(pending_interrupts)} pending human-in-the-loop interrupt(s).")
        st.json(pending_interrupts)

    st.write("")
    with st.expander("Inspect full workflow response", expanded=False):
        st.json(current)


# -------------------------- Inventory ----------------------------

def render_inventory():
    page_heading(
        "Inventory intelligence",
        "Review critical stock exposure and replenishment signals returned by the inventory analysis tools.",
        "INVENTORY CONTROL",
    )
    if not inventory:
        st.info("Run a workflow to retrieve inventory intelligence.")
        return

    summary = find_summary(inventory.get("tool_results", []), "total_products")
    a, b, c = st.columns(3)
    a.metric("Products monitored", summary.get("total_products", "—"))
    b.metric("Critical products", summary.get("critical_products", "—"))
    c.metric("Replenishment required", summary.get("products_requiring_replenishment", "—"))

    if inventory.get("summary"):
        st.markdown(inventory["summary"])

    rows = parse_tool_result_items(inventory.get("tool_results", []))
    product_rows = [
        row for row in rows
        if "product_id" in row and "total_products" not in row
    ]
    if product_rows:
        st.subheader("Critical product records")
        df = pd.DataFrame(product_rows)
        st.dataframe(df, width="stretch", hide_index=True)
    else:
        st.info("No product-level records were returned by the inventory tools.")
    with st.expander("Raw inventory tool results"):
        st.json(inventory.get("tool_results", []))


# -------------------------- Suppliers ----------------------------

def render_suppliers():
    page_heading(
        "Supplier intelligence",
        "Explore supplier scoring, category distribution and the lowest-scoring supplier records.",
        "SUPPLIER PERFORMANCE",
    )
    if not supplier:
        st.info("Run a workflow to retrieve supplier intelligence.")
        return

    summary = find_summary(supplier.get("tool_results", []), "total_suppliers")
    a, b, c = st.columns(3)
    a.metric("Suppliers tracked", summary.get("total_suppliers", "—"))
    b.metric("Average supplier score", summary.get("average_supplier_score", "—"))
    categories = summary.get("supplier_categories", {})
    c.metric("Supplier categories", len(categories) if isinstance(categories, dict) else "—")

    if supplier.get("summary"):
        st.markdown(supplier["summary"])

    rows = parse_tool_result_items(supplier.get("tool_results", []))
    supplier_rows = [
        row for row in rows
        if "supplier_id" in row and "total_suppliers" not in row
    ]
    if supplier_rows:
        st.subheader("Supplier records")
        st.dataframe(pd.DataFrame(supplier_rows), width="stretch", hide_index=True)
    else:
        st.info("No supplier-level records were returned.")
    with st.expander("Raw supplier tool results"):
        st.json(supplier.get("tool_results", []))


# ----------------------- Procurement / HITL ---------------------

def render_procurement():
    page_heading(
        "Procurement & approvals",
        "Review the generated purchase order, inspect policy validation and submit a human decision to resume the workflow.",
        "CONTROLLED PROCUREMENT",
    )
    if not thread_id:
        st.info("Start a workflow first.")
        return

    st.markdown(f"**Active thread:** `{thread_id}`")
    col_load, col_hint = st.columns([1, 2])
    with col_load:
        load_clicked = st.button("Load approval request", type="primary", width="stretch")
    with col_hint:
        st.caption("Approval requests are fetched from the FastAPI approval endpoint.")

    if load_clicked:
        try:
            refresh_approval()
            st.success("Approval request loaded.")
        except Exception as exc:
            show_error(exc)

    approval = st.session_state.approval_response
    if approval:
        if approval.get("approval_pending") is False:
            st.info("There is no pending approval for this workflow.")
            st.json(approval)
        else:
            request = approval.get("approval_request", {}) or {}
            purchase_order = request.get("purchase_order", {}) or {}
            validation = request.get("policy_validation", {}) or {}
            lines = purchase_order.get("lines", []) or []

            with st.container(border=True):
                st.markdown("#### Purchase order review")
                p1, p2, p3 = st.columns(3)
                p1.metric("Purchase order", purchase_order.get("purchase_order_id", "—"))
                p2.metric("Total amount", money(purchase_order.get("total_amount", 0), purchase_order.get("currency", "INR")))
                p3.metric("Budget remaining", money(validation.get("budget_remaining", 0), purchase_order.get("currency", "INR")))
                st.write(
                    f"**Supplier:** {purchase_order.get('supplier_name', '—')} "
                    f"({purchase_order.get('supplier_id', '—')})"
                )
                st.write(f"**Currency:** {purchase_order.get('currency', '—')}")
                if lines:
                    st.dataframe(pd.DataFrame(lines), width="stretch", hide_index=True)

                if validation.get("valid") is True:
                    st.success("Policy validation passed.")
                else:
                    st.error("Policy validation did not pass.")
                if validation.get("errors"):
                    st.error("\n".join(validation["errors"]))
                if validation.get("warnings"):
                    st.warning("\n".join(validation["warnings"]))

            st.write("")
            with st.container(border=True):
                st.markdown("#### Human decision")
                reviewer = st.text_input("Reviewer", value="Procurement Manager")
                comments = st.text_area("Review comments", value="")
                decision = st.radio(
                    "Decision", ["APPROVE", "REJECT", "MODIFY"], horizontal=True
                )
                quantities = {}
                if decision == "MODIFY":
                    st.caption("Enter the revised quantity for each PO line.")
                    for line in lines:
                        pid = line.get("product_id")
                        quantities[pid] = st.number_input(
                            f"{pid} — {line.get('product_name', '')}",
                            min_value=1,
                            value=int(line.get("quantity", 1)),
                            step=1,
                            key=f"modify_{pid}",
                        )
                if st.button("Submit decision and resume workflow", type="primary", width="stretch"):
                    if len(reviewer.strip()) < 2:
                        st.error("Reviewer must contain at least two characters.")
                    elif decision == "MODIFY" and not quantities:
                        st.error("No purchase-order lines are available to modify.")
                    else:
                        try:
                            with st.spinner("Submitting decision and resuming LangGraph..."):
                                response = submit_approval(
                                    decision, reviewer.strip(), comments.strip(), quantities
                                )
                            st.success("Decision submitted. Backend response:")
                            st.json(response)
                            st.info(
                                "For MODIFY, refresh and load the approval request again after "
                                "policy revalidation to review the revised purchase order."
                            )
                        except Exception as exc:
                            show_error(exc)
    else:
        st.info("Select **Load approval request** to retrieve the pending human approval interrupt.")

    if po:
        with st.expander("Purchase order draft from workflow state"):
            st.json(po)


# ----------------------------- Raw data --------------------------

def render_raw():
    page_heading(
        "Workflow data inspector",
        "Inspect the raw API response for debugging, traceability and integration verification.",
        "DEVELOPER INSPECTOR",
    )
    if not current_payload():
        st.info("No workflow response is available.")
    else:
        st.json(current_payload())


# ---------------------------- Router -----------------------------

page = st.session_state.page
if page == "Executive Dashboard":
    render_dashboard()
elif page == "AI Supply Chain Assistant":
    render_assistant()
elif page == "Workflow Monitor":
    render_workflow_monitor()
elif page == "Inventory Intelligence":
    render_inventory()
elif page == "Supplier Intelligence":
    render_suppliers()
elif page == "Procurement & Approvals":
    render_procurement()
else:
    render_raw()

st.markdown("---")
st.caption(
    "SupplyMind AI Control Tower · Synthetic demonstration data · "
    "Human approval required · Procurement execution is simulated"
)
