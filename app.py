"""Store revenue dashboard for the store managers.

From this folder, in the JupyterLab terminal:  streamlit run app.py
"""
import pandas as pd
import streamlit as st

from pipeline.db import get_engine
from pipeline.extract import extract_payments, extract_targets
from pipeline.settings import REPORT_END, REPORT_START
from pipeline.transform import add_targets, clean_payments, clean_targets, summarise_by_store_month

st.set_page_config(page_title="Store revenue", layout="wide")
st.title("Store revenue against target")


# engine = get_engine()
# payments = extract_payments(engine, REPORT_START, REPORT_END)
# targets = extract_targets()
# summary = summarise_by_store_month(clean_payments(payments))
# report = add_targets(summary, clean_targets(targets))
# report = pd.read_csv(ROOT / "data" / "snapshot" / "store_monthly_revenue.csv", parse_dates=["month"])

@st.cache_data(ttl=3600)
def build_report() -> pd.DataFrame:
    engine = get_engine()
    payments = extract_payments(engine, REPORT_START, REPORT_END)
    summary = summarise_by_store_month(clean_payments(payments))
    return add_targets(summary, clean_targets(extract_targets()))

report = build_report()


store = st.selectbox("Store", sorted(report["store_id"].unique()))
store_report = report[report["store_id"] == store].sort_values("month")

latest = store_report.iloc[-1]
left, right = st.columns(2)
left.metric(f"Revenue, {latest['month']:%B %Y}", f"£{latest['revenue']:,.2f}")
right.metric("Revenue as % of target", f"{latest['pct_of_target']:.1f}%")

st.bar_chart(store_report.set_index("month")[["revenue", "target_gbp"]], stack=False)
st.dataframe(store_report, hide_index=True)
