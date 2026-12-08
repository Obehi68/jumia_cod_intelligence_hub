import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
from pathlib import Path

st.set_page_config(page_title="Jumia COD Intelligence Hub", page_icon="📦", layout="wide")

st.markdown("""
<style>
.block-container {padding-top: 1.5rem; padding-bottom: 2rem;}
div[data-testid="stMetric"] {background: #f7f8fa; border: 1px solid #e5e7eb; padding: 14px; border-radius: 12px;}
.small-note {font-size: .86rem; color: #6b7280;}
</style>
""", unsafe_allow_html=True)

st.title("Jumia Nigeria | COD Intelligence Hub")
st.caption("Operational analytics prototype • Synthetic demonstration data • NGN")

REQUIRED = [
    "Order_ID","Order_Date","Payment_Method","Order_Value_NGN","Delivery_Zone","Zone_Type",
    "Address_Valid","Customer_Confirmed","Courier_ID","Delivery_Attempts","Failure_Reason",
    "Delivery_Status","Delivery_Cost_NGN","Redelivery_Cost_NGN","Intervention_Cost_NGN"
]

@st.cache_data
def load_sample():
    return pd.read_csv("sample_orders.csv")
def normalise_bool(series):
    if series.dtype == bool:
        return series
    return series.astype(str).str.strip().str.lower().map({
        "true": True, "1": True, "yes": True, "y": True,
        "false": False, "0": False, "no": False, "n": False
    })

def prepare_data(raw):
    d = raw.copy()
    missing = [c for c in REQUIRED if c not in d.columns]
    if missing:
        raise ValueError("Missing required columns: " + ", ".join(missing))
    d["Order_Date"] = pd.to_datetime(d["Order_Date"], errors="coerce")
    for c in ["Address_Valid","Customer_Confirmed"]:
        d[c] = normalise_bool(d[c])
    numeric = ["Order_Value_NGN","Delivery_Attempts","Delivery_Cost_NGN","Redelivery_Cost_NGN","Intervention_Cost_NGN"]
    for c in numeric:
        d[c] = pd.to_numeric(d[c], errors="coerce")
    d["Payment_Method"] = d["Payment_Method"].astype(str).str.strip()
    d["Delivery_Status"] = d["Delivery_Status"].astype(str).str.strip()
    d["Failure_Reason"] = d["Failure_Reason"].fillna("Not recorded").astype(str)
    d["Delivery_Zone"] = d["Delivery_Zone"].fillna("Unknown").astype(str)
    d["Zone_Type"] = d["Zone_Type"].fillna("Unknown").astype(str)
    d["Courier_ID"] = d["Courier_ID"].fillna("Unknown").astype(str)
    d = d.dropna(subset=["Order_ID","Order_Date","Order_Value_NGN","Delivery_Attempts"])
    return d

def add_decision_logic(d):
    d = d.copy()
    def assess(r):
        flags=[]
        actions=[]
        # COD itself is deliberately not a risk factor.
        if pd.isna(r["Address_Valid"]) or not bool(r["Address_Valid"]):
            flags.append("Address needs validation")
            actions.append("Contact customer to correct address before dispatch")
        if pd.isna(r["Customer_Confirmed"]) or not bool(r["Customer_Confirmed"]):
            flags.append("No delivery confirmation recorded")
            actions.append("Send a polite delivery-window confirmation")
        if r["Failure_Reason"] == "Courier delay":
            flags.append("Prior/recorded courier delay")
            actions.append("Review courier capacity and offer a new delivery window")
        if r["Failure_Reason"] == "Customer unavailable":
            flags.append("Customer previously unavailable")
            actions.append("Contact customer to agree a suitable delivery window")
        if r["Failure_Reason"] in ["Incorrect/incomplete address","Unable to locate address"]:
            flags.append("Address-related failure reason")
            actions.append("Verify landmark or map pin before another attempt")
        if r["Failure_Reason"] == "Customer refusal":
            flags.append("Customer refusal recorded")
            actions.append("Customer service to confirm intent; do not auto-redeliver")
        if not flags:
            flags=["No rule-based trigger identified"]
            actions=["Proceed through normal dispatch process"]
        score=min(90, 25*sum(x in flags for x in [
            "Address needs validation","No delivery confirmation recorded",
            "Prior/recorded courier delay","Customer previously unavailable",
            "Address-related failure reason","Customer refusal"
        ]))
        if score >= 50:
            band="Review before dispatch"
        elif score >= 25:
            band="Check / confirm"
        else:
            band="Standard process"
        return pd.Series([score,band,"; ".join(flags),"; ".join(dict.fromkeys(actions))])
    d[["Rule_Indicator","Review_Band","Risk_Indicators","Recommended_Action"]] = d.apply(assess,axis=1)
    return d

def money(x):
    return f"₦{x:,.0f}"

st.sidebar.header("Data and filters")
uploaded = st.sidebar.file_uploader("Upload your own CSV (optional)", type=["csv"])
if uploaded:
    try:
        raw = pd.read_csv(uploaded)
        data_source = "Uploaded CSV"
    except Exception as e:
        st.error(f"Could not read CSV: {e}")
        st.stop()
else:
    raw = load_sample()
    data_source = "Built-in synthetic sample"

try:
    df = prepare_data(raw)
except Exception as e:
    st.error(str(e))
    st.info("Use the downloadable sample CSV or follow the column guide in the README.")
    st.stop()

df = add_decision_logic(df)
st.sidebar.caption(f"Source: {data_source} • {len(df):,} valid rows")


# Get date boundaries from the dataset
min_date = df["Order_Date"].min().date()
max_date = df["Order_Date"].max().date()

# Get all available filter options from the original dataset
all_zones = sorted(df["Delivery_Zone"].dropna().astype(str).unique().tolist())
all_couriers = sorted(df["Courier_ID"].dropna().astype(str).unique().tolist())
all_payments = sorted(df["Payment_Method"].dropna().astype(str).unique().tolist())
all_statuses = sorted(df["Delivery_Status"].dropna().astype(str).unique().tolist())

# Reset filters button
if st.sidebar.button("Reset filters", use_container_width=True):

    st.session_state["date_filter"] = (min_date, max_date)
    st.session_state["zone_filter"] = all_zones
    st.session_state["courier_filter"] = all_couriers
    st.session_state["payment_filter"] = all_payments
    st.session_state["status_filter"] = all_statuses

    st.rerun()

# Date filter
date_range = st.sidebar.date_input(
    "Order date range",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date,
    key="date_filter"
)

if isinstance(date_range, tuple) and len(date_range) == 2:
    d0, d1 = date_range
else:
    d0, d1 = min_date, max_date

# Delivery zone filter
selected_zones = st.sidebar.multiselect(
    "Delivery zone",
    options=all_zones,
    default=all_zones,
    key="zone_filter"
)

# Courier filter
selected_couriers = st.sidebar.multiselect(
    "Courier",
    options=all_couriers,
    default=all_couriers,
    key="courier_filter"
)

# Payment method filter
selected_payments = st.sidebar.multiselect(
    "Payment method",
    options=all_payments,
    default=all_payments,
    key="payment_filter"
)

# Delivery status filter
selected_statuses = st.sidebar.multiselect(
    "Delivery status",
    options=all_statuses,
    default=all_statuses,
    key="status_filter"
)

# Apply all selected filters
filtered = df[
    (df["Order_Date"].dt.date >= d0) &
    (df["Order_Date"].dt.date <= d1) &
    (df["Delivery_Zone"].astype(str).isin(selected_zones)) &
    (df["Courier_ID"].astype(str).isin(selected_couriers)) &
    (df["Payment_Method"].astype(str).isin(selected_payments)) &
    (df["Delivery_Status"].astype(str).isin(selected_statuses))
].copy()

# Handle empty results
if filtered.empty:
    st.warning(
        "No orders match the selected filters. "
        "Adjust the filters in the sidebar."
    )
    st.stop()

    st.warning("No orders match the selected filters. Adjust the filters in the sidebar.")
    st.stop()

tab1,tab2,tab3,tab4 = st.tabs(["Performance overview","Order review","Intervention simulator","Data quality & fairness"])

with tab1:
    st.subheader("Delivery performance")
    total=len(filtered)
    delivered=filtered["Delivery_Status"].eq("Delivered").sum()
    first_attempt=(filtered["Delivery_Status"].eq("Delivered") & filtered["Delivery_Attempts"].eq(1)).sum()
    failed=filtered["Delivery_Status"].isin(["Failed","Customer refused"]).sum()
    redelivery=filtered["Delivery_Attempts"].gt(1).sum()
    success_rate=delivered/total if total else 0
    first_rate=first_attempt/total if total else 0
    fail_rate=failed/total if total else 0
    avg_cost=filtered["Delivery_Cost_NGN"].fillna(0).add(filtered["Redelivery_Cost_NGN"].fillna(0)).mean()
    c=st.columns(5)
    c[0].metric("Orders",f"{total:,}")
    c[1].metric("Successful delivery",f"{success_rate:.1%}")
    c[2].metric("First-attempt delivery",f"{first_rate:.1%}")
    c[3].metric("Failed / refused",f"{fail_rate:.1%}")
    c[4].metric("Redelivery rate",f"{redelivery/total:.1%}")
    st.caption("Definitions: successful delivery = status Delivered; first-attempt delivery = Delivered with one attempt; failed/refused = status Failed or Customer refused. These are prototype definitions and should be aligned with Jumia's operational definitions.")
    left,right=st.columns(2)
    with left:
        by_zone=filtered.groupby("Delivery_Zone",as_index=False).agg(Orders=("Order_ID","count"),Delivered=("Delivery_Status",lambda s:(s=="Delivered").sum()))
        by_zone["Delivery success rate"]=by_zone["Delivered"]/by_zone["Orders"]
        fig=px.bar(by_zone.sort_values("Delivery success rate"),x="Delivery success rate",y="Delivery_Zone",orientation="h",hover_data=["Orders"],title="Successful delivery rate by zone",range_x=[0,1])
        st.plotly_chart(fig,use_container_width=True)
    with right:
        reasons=filtered[filtered["Failure_Reason"].ne("None")].groupby("Failure_Reason",as_index=False).size().sort_values("size",ascending=False)
        fig=px.bar(reasons,x="size",y="Failure_Reason",orientation="h",title="Recorded failure reasons",labels={"size":"Orders","Failure_Reason":"Reason"})
        st.plotly_chart(fig,use_container_width=True)
    daily=filtered.assign(Order_Day=filtered["Order_Date"].dt.to_period("W").astype(str)).groupby("Order_Day",as_index=False).agg(Orders=("Order_ID","count"),Delivered=("Delivery_Status",lambda s:(s=="Delivered").sum()))
    daily["Success rate"]=daily["Delivered"]/daily["Orders"]
    st.plotly_chart(px.line(daily,x="Order_Day",y="Success rate",markers=True,title="Weekly delivery success trend",range_y=[0,1]),use_container_width=True)
    st.subheader("Courier comparison")
    courier=filtered.groupby("Courier_ID",as_index=False).agg(Orders=("Order_ID","count"),Delivered=("Delivery_Status",lambda s:(s=="Delivered").sum()),Mean_delivery_cost=("Delivery_Cost_NGN","mean"))
    courier["Success rate"]=courier["Delivered"]/courier["Orders"]
    st.dataframe(courier.sort_values("Success rate",ascending=False).style.format({"Success rate":"{:.1%}","Mean_delivery_cost":"₦{:,.0f}"}),use_container_width=True)

with tab2:
    st.subheader("Order-level decision support")
    st.caption("The indicator below is a transparent rule count, not a trained model or a calibrated probability of failure. COD status does not increase the indicator.")
    review=filtered.copy()
    search=st.text_input("Find order ID",placeholder="e.g. JM-00042")
    if search:
        review=review[review["Order_ID"].astype(str).str.contains(search,case=False,na=False)]
    bands=["All","Review before dispatch","Check / confirm","Standard process"]
    band=st.selectbox("Review band",bands)
    if band!="All":
        review=review[review["Review_Band"]==band]
    cols=["Order_ID","Order_Date","Payment_Method","Order_Value_NGN","Delivery_Zone","Courier_ID","Delivery_Attempts","Delivery_Status","Rule_Indicator","Review_Band","Risk_Indicators","Recommended_Action"]
    st.dataframe(review[cols].sort_values("Rule_Indicator",ascending=False),use_container_width=True,hide_index=True)
    if len(review):
        selected=st.selectbox("Inspect an order",review["Order_ID"].tolist())
        row=review[review["Order_ID"]==selected].iloc[0]
        st.markdown(f"**{selected} — {row['Review_Band']}**")
        a,b,c=st.columns(3)
        a.metric("Rule indicator",f"{int(row['Rule_Indicator'])}/100")
        b.metric("Payment",row["Payment_Method"])
        c.metric("Status",row["Delivery_Status"])
        st.write("**Observed indicators:**",row["Risk_Indicators"])
        st.write("**Suggested next step:**",row["Recommended_Action"])
        st.warning("Human review required. Do not automatically cancel an order, restrict COD, or penalise a customer based on this prototype.")

with tab3:
    st.subheader("Intervention economics simulator")
    st.caption("Change assumptions to test whether a proposed intervention could be economically worthwhile. Inputs are illustrative, not measured Jumia results.")
    x,y,z=st.columns(3)
    with x:
        targeted=x.number_input("Orders targeted",min_value=0,max_value=10000000,value=int(len(filtered)),step=100)
        failure_rate=x.slider("Baseline failure rate (%)",0,100,20)
    with y:
        prevent_share=y.slider("Share of failures prevented (%)",0,100,25)
        avoid_cost=y.number_input("Avoidable cost per prevented failure (₦)",min_value=0,value=1500,step=100)
    with z:
        intervention_cost=z.number_input("Intervention cost per targeted order (₦)",min_value=0,value=100,step=10)
        extra_cost=z.number_input("Other fixed pilot cost (₦)",min_value=0,value=0,step=1000)
    failures_prevented=targeted*(failure_rate/100)*(prevent_share/100)
    savings=failures_prevented*avoid_cost
    spend=targeted*intervention_cost+extra_cost
    net=savings-spend
    m=st.columns(4)
    m[0].metric("Estimated failures prevented",f"{failures_prevented:,.1f}")
    m[1].metric("Estimated savings",money(savings))
    m[2].metric("Intervention spend",money(spend))
    m[3].metric(
    "Estimated net benefit",
    money(net),
    delta=net,
    delta_color="normal"
)
    if net>0:
        st.success("Positive estimated net benefit under these assumptions. Validate through a controlled pilot before scaling.")
    elif net<0:
        st.warning("Negative estimated net benefit under these assumptions. Revisit targeting, cost or effectiveness.")
    else:
        st.info("Break-even under these assumptions.")
    st.caption(
    "Illustrative estimates. Actual savings depend on costs ")

with tab4:
    st.subheader("Data quality checks")
    st.caption(
        "This section assesses the completeness and consistency "
        "of the uploaded delivery data. It identifies missing values "
        "and potential data issues that may affect analytical results."
    )
    quality=pd.DataFrame({
        "Field":["Order_ID","Order_Date","Address_Valid","Customer_Confirmed","Failure_Reason","Delivery_Status","Delivery_Cost_NGN"],
        "Missing values":[df[c].isna().sum() if c in df else 0 for c in ["Order_ID","Order_Date","Address_Valid","Customer_Confirmed","Failure_Reason","Delivery_Status","Delivery_Cost_NGN"]],
        "Completeness (%)":[(1-df[c].isna().mean())*100 if c in df else 0 for c in ["Order_ID","Order_Date","Address_Valid","Customer_Confirmed","Failure_Reason","Delivery_Status","Delivery_Cost_NGN"]]
    })
    st.dataframe(quality.style.format({"Completeness (%)":"{:.1f}%"}),use_container_width=True,hide_index=True)
    st.subheader("Fairness / service monitoring")
st.caption(
    "This section compares delivery performance and intervention "
    "activity across delivery zones to identify differences in service "
    "outcomes and potential inconsistencies in review activity.")
fair=filtered.groupby("Zone_Type",as_index=False).agg(Orders=("Order_ID","count"),Review_triggered=("Rule_Indicator",lambda s:(s>0).sum()),Delivered=("Delivery_Status",lambda s:(s=="Delivered").sum()))
fair["Trigger rate"]=fair["Review_triggered"]/fair["Orders"]
fair["Delivery success rate"]=fair["Delivered"]/fair["Orders"]
st.dataframe(fair.style.format({"Trigger rate":"{:.1%}","Delivery success rate":"{:.1%}"}),use_container_width=True)
st.caption("Differences are signals for investigation, not proof of unfairness or customer behaviour. Check sample sizes, logistics conditions, missingness and intervention outcomes before drawing conclusions.")

st.divider()
st.subheader("Export filtered dataset")
st.download_button("Download filtered orders and rule indicators",filtered.to_csv(index=False).encode("utf-8"),"cod_intelligence_filtered.csv","text/csv")
st.caption("Prototype disclosure: This app uses simulated order-level data. It is not a Jumia production system. Rule indicators are illustrative and are not validated predictions of customer behaviour. Use anonymised data only; do not upload names, phone numbers or full addresses.")
