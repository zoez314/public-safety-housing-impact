import streamlit as st
import pandas as pd
import plotly.express as px

from analysis.did import did_summary
from utils.data_utils import load_events, load_housing_prices
from utils.metrics import compute_before_after_metrics

# ----------------- Page Config -----------------
st.set_page_config(
    page_title="Public Safety Events & Housing Market Response",
    page_icon="📍",
    layout="wide"
)

# Use a consistent Plotly theme; we'll override layout to match dark UI
px.defaults.template = "plotly_white"


# ----------------- Helper: Plotly dark styling -----------------
def apply_dark_plotly_style(fig, event_date=None, vline_color="#f97316"):
    """Apply a consistent dark / transparent Plotly style (safe for pandas Timestamp)."""
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#e6edf3"),
        title_font=dict(size=16),
        margin=dict(l=40, r=20, t=50, b=40),
        legend=dict(
            font=dict(color="#e6edf3"),
            bgcolor="rgba(0,0,0,0)"
        ),
    )

    fig.update_yaxes(
        tickfont=dict(color="rgba(230,237,243,0.70)"),
        title_font=dict(color="rgba(230,237,243,0.85)"),
        gridcolor="rgba(230,237,243,0.15)",
        zerolinecolor="rgba(230,237,243,0.15)",
    )

    fig.update_xaxes(
        tickfont=dict(color="rgba(230,237,243,0.70)"),
        title_font=dict(color="rgba(230,237,243,0.85)"),
        gridcolor="rgba(230,237,243,0.10)",
        zerolinecolor="rgba(230,237,243,0.10)",
    )

    # ---- SAFE event line: use add_shape (no annotation math inside Plotly) ----
    if event_date is not None:
        # force to ISO string (works for date axis reliably)
        x0 = pd.to_datetime(event_date).strftime("%Y-%m-%d")

        fig.add_shape(
            type="line",
            xref="x",
            yref="paper",
            x0=x0,
            x1=x0,
            y0=0,
            y1=1,
            line=dict(color=vline_color, width=2.5, dash="dot"),
            opacity=0.9,
        )

        # optional label (also safe)
        fig.add_annotation(
            x=x0,
            y=1.02,
            xref="x",
            yref="paper",
            text="Event",
            showarrow=False,
            font=dict(color="#fbbf24", size=12),
            align="left",
        )

    return fig


# ----------------- UI Styling (Soft Futuristic Blue) -----------------
st.markdown(
    """
    <style>
    /* ===== Overall background ===== */
    [data-testid="stAppViewContainer"] {
        background: radial-gradient(
            circle at top left,
            #0b1c2d 0%,
            #0a1625 40%,
            #070f1c 100%
        );
        color: #e6edf3;
    }

    [data-testid="stSidebar"] {
        background: linear-gradient(
            180deg,
            #0e2238 0%,
            #0b1c2d 100%
        );
        border-right: 1px solid rgba(255,255,255,0.10);
    }

    .block-container {
        padding-top: 1.2rem;
        padding-bottom: 2rem;
        max-width: 1200px;
    }

    header, footer {visibility: hidden;}

    /* ===== Typography ===== */
    h1, h2, h3, h4 { color: #f9fafb; }
    .muted { color: rgba(230,237,243,0.70); }
    .small { font-size: 0.92rem; }

    /* ===== Header wrap ===== */
    .header-wrap {
        background: rgba(31,41,55,0.65);
        border: 1px solid rgba(255,255,255,0.10);
        border-radius: 16px;
        padding: 14px 16px;
        box-shadow: 0 10px 30px rgba(0,0,0,0.28);
        backdrop-filter: blur(6px);
    }

    /* ===== Cards ===== */
    .card {
        background: rgba(31,41,55,0.60);
        border: 1px solid rgba(255,255,255,0.10);
        border-radius: 16px;
        padding: 14px 16px;
        box-shadow: 0 10px 30px rgba(0,0,0,0.28);
        backdrop-filter: blur(6px);
    }

    .card-title {
        font-size: 0.95rem;
        color: rgba(230,237,243,0.90);
        margin-bottom: 6px;
    }

    .badge {
        display:inline-block;
        padding: 0.25rem 0.6rem;
        border-radius: 999px;
        border: 1px solid rgba(255,255,255,0.18);
        font-size: 0.85rem;
        color: #e6edf3;
        background: rgba(17,24,39,0.6);
        white-space: nowrap;
    }

    /* ===== Metrics ===== */
    [data-testid="stMetricValue"] { color: #f9fafb; }
    [data-testid="stMetricLabel"] { color: rgba(230,237,243,0.70); }

    /* ===== Sidebar input readability (important!) ===== */
    [data-testid="stSidebar"] label {
        color: rgba(230,237,243,0.75) !important;
    }
    [data-testid="stSidebar"] .stSelectbox div[data-baseweb="select"] > div {
        background: rgba(255,255,255,0.95) !important;
        color: #0b1220 !important;
        border-radius: 10px !important;
    }
    [data-testid="stSidebar"] .stSelectbox svg {
        fill: #0b1220 !important;
    }
    </style>
    """,
    unsafe_allow_html=True
)


# ----------------- Header -----------------
st.markdown(
    """
    <div class="header-wrap">
      <div style="display:flex; justify-content:space-between; align-items:center; gap:12px;">
        <h2 style="margin:0;">📍 Public Safety Events & Housing Market Response</h2>
        <span class="badge">Event Study • DID • Dashboard</span>
      </div>
      <p class="muted small" style="margin:0.4rem 0 0 0;">
        Decision-support analytics exploring how major public safety events may affect nearby housing markets.
        This is not real-time alerting or investment advice.
      </p>
    </div>
    """,
    unsafe_allow_html=True
)
st.write("")


# ----------------- Load Data -----------------
events = load_events("data/events.csv")
prices = load_housing_prices("data/housing_prices.csv")


# ----------------- Sidebar Controls -----------------
st.sidebar.header("Controls")
st.sidebar.caption("Choose an event and compare a treatment region vs a control region.")

events["date"] = pd.to_datetime(events["date"])

# Extract "(x killed, y injured)" from event_name if present
ki = events["event_name"].astype(str).str.extract(r"\((\d+)\s+killed,\s+(\d+)\s+injured\)", expand=True)
events["killed"] = pd.to_numeric(ki[0], errors="coerce")
events["injured"] = pd.to_numeric(ki[1], errors="coerce")

# event_label (add an ID to avoid duplicates)
events["event_label"] = (
    events["date"].dt.strftime("%Y-%m-%d")
    + " | Washington, DC"
    + " | K:"
    + events["killed"].fillna(0).astype(int).astype(str)
    + " I:"
    + events["injured"].fillna(0).astype(int).astype(str)
    + " | ID:"
    + events.index.astype(str)
)

selected_label = st.sidebar.selectbox("Select an event", events["event_label"].tolist())

selected_event = events[events["event_label"] == selected_label].iloc[0]
selected_event_name = selected_event["event_name"]
event_date = selected_event["date"]

# Selected event summary card
st.sidebar.markdown(
    f"""
    <div class="card">
        <div class="card-title">📍 Selected Event</div>
        <div class="small">
            <b>Date:</b> {pd.to_datetime(event_date).date()}<br/>
            <b>Location:</b> Washington, DC<br/>
            <b>Severity:</b> K:{int(selected_event.get("killed", 0) or 0)} 
            I:{int(selected_event.get("injured", 0) or 0)}
        </div>
    </div>
    """,
    unsafe_allow_html=True
)

regions = sorted(prices["region"].unique().tolist())
if not regions:
    st.error("No regions found in housing_prices.csv.")
    st.stop()

# Default: event location as treatment if exists
default_treatment = regions.index("Washington, DC") if "Washington, DC" in regions else 0

st.sidebar.markdown(
    """
    <div class="small muted">
    By default, the event location is selected as the treatment region.
    You may change this to explore alternative assumptions.
    </div>
    """,
    unsafe_allow_html=True
)

selected_region = st.sidebar.selectbox(
    "Treatment region (area of price response)",
    regions,
    index=default_treatment
)

control_candidates = [r for r in regions if r != selected_region]
if not control_candidates:
    st.sidebar.error("You need at least 2 regions to select a control region.")
    st.stop()

control_region = st.sidebar.selectbox(
    "Control region (comparison area)",
    control_candidates
)

st.sidebar.markdown(
    """
    <div class="small muted">
    The control region helps account for broader housing market trends
    unrelated to the selected event.
    </div>
    """,
    unsafe_allow_html=True
)

months_before = st.sidebar.slider("Months before event", 3, 24, 12)
months_after = st.sidebar.slider("Months after event", 3, 24, 12)


# ----------------- Filter Region Data -----------------
df_region = prices[prices["region"] == selected_region].copy()
df_control = prices[prices["region"] == control_region].copy()


# ----------------- DID Summary -----------------
did_res = did_summary(
    treatment=df_region,
    control=df_control,
    event_date=event_date,
    months_before=months_before,
    months_after=months_after
)


# ----------------- Compute Treatment Metrics -----------------
res = compute_before_after_metrics(
    df_region=df_region,
    event_date=event_date,
    months_before=months_before,
    months_after=months_after
)
window = res["window_df"]


# ----------------- Layout -----------------
col_left, col_right = st.columns([1.2, 1.0])

with col_left:
    st.subheader("📈 Price Trend Around the Event (Treatment)")

    if window.empty:
        st.warning("No data available in the selected time window. Try expanding the window.")
    else:
        # Treatment-only trend
        fig = px.line(
            window,
            x="date",
            y="median_price",
            title=f"{selected_region} — Median Price (Event: {selected_event_name})",
            color_discrete_sequence=["#38bdf8"],  # cyan
        )

        fig.update_traces(
            line=dict(width=3),
            hovertemplate="%{x|%b %Y}<br>$%{y:,.0f}<extra></extra>"
        )

        apply_dark_plotly_style(fig, event_date=event_date, vline_color="#f97316")
        st.plotly_chart(fig, use_container_width=True)
        st.caption("Dotted line indicates the event date.")

        # Treatment vs Control trend (full window)
        st.subheader("📉 Treatment vs Control Trend (Window)")

        t_plot = did_res["t_window_df"][["date", "median_price"]].copy()
        t_plot["group"] = f"Treatment: {selected_region}"

        c_plot = did_res["c_window_df"][["date", "median_price"]].copy()
        c_plot["group"] = f"Control: {control_region}"

        plot_df = pd.concat([t_plot, c_plot], ignore_index=True)

        fig2 = px.line(
            plot_df,
            x="date",
            y="median_price",
            color="group",
            title="Median Price Trend (Treatment vs Control)",
            color_discrete_sequence=["#38bdf8", "#a78bfa"],  # cyan vs violet
        )

        fig2.update_traces(
            line=dict(width=3),
            hovertemplate="%{x|%b %Y}<br>$%{y:,.0f}<extra></extra>"
        )

        apply_dark_plotly_style(fig2, event_date=event_date, vline_color="#f97316")
        st.plotly_chart(fig2, use_container_width=True)

        # Parallel trends check (pre-event only)
        st.subheader("🔍 Parallel Trends Check (Pre-Event)")

        pre_t = t_plot[t_plot["date"] < event_date].copy()
        pre_c = c_plot[c_plot["date"] < event_date].copy()
        pre_df = pd.concat([pre_t, pre_c], ignore_index=True)

        if len(pre_df) > 0:
            fig_pre = px.line(
                pre_df,
                x="date",
                y="median_price",
                color="group",
                title="Pre-Event Median Price Trends",
                color_discrete_sequence=["#38bdf8", "#a78bfa"],
            )
            fig_pre.update_traces(line=dict(width=3))
            apply_dark_plotly_style(fig_pre, event_date=None)
            st.plotly_chart(fig_pre, use_container_width=True)
        else:
            st.info("Not enough pre-event data to assess parallel trends.")


with col_right:
    st.subheader("📊 Before vs After Summary (Treatment)")
    st.caption("Summary metrics are computed within the selected time window.")

    st.metric("Before (avg)", f"${res['before_avg']:,.0f}" if pd.notna(res["before_avg"]) else "N/A")
    st.metric("After (avg)", f"${res['after_avg']:,.0f}" if pd.notna(res["after_avg"]) else "N/A")

    if pd.notna(res["pct_change"]):
        st.metric("Change", f"{res['pct_change']:.2f}%")
    else:
        st.metric("Change", "N/A")

    st.markdown("### 🧪 Difference-in-Differences (DID)")
    if pd.notna(did_res.get("did_pct")):
        st.metric("DID Effect (approx.)", f"{did_res['did_pct']:.2f}%")
    else:
        st.metric("DID Effect (approx.)", "N/A")

    st.caption(
        f"DID compares {selected_region} vs {control_region}: "
        "[(T_after−T_before) − (C_after−C_before)]."
    )

    st.markdown("### 🧠 Notes (Interpretation)")
    st.write(
        f"""
- Window: **{res['start_before'].date()} → {res['end_after'].date()}**
- We compare a **treatment region** (near the event) against a **control region** to account for broader market trends.
- The DID estimate measures: **(T_after − T_before) − (C_after − C_before)**.
- Parallel trends are assessed visually using **pre-event** trends; interpret DID cautiously if pre-event trends diverge.
- This dashboard is intended for **public policy awareness and market insight**, not investment advice.
"""
    )

st.markdown("---")
st.subheader("🧾 Data Preview")

if not window.empty:
    st.dataframe(window[["date", "region", "median_price", "period"]].head(12), use_container_width=True)
else:
    st.info("No rows to preview for the current window.")

st.markdown("---")
st.caption(
    "Disclaimer: This dashboard provides analytical insights for public policy awareness and market understanding. "
    "It does not provide investment, legal, or safety advice."
)