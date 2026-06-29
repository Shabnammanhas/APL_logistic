import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st

st.set_page_config(layout="wide", page_title="APL Logistics Commercial Intelligence Dashboard")


@st.cache_data(show_spinner=False)
def load_and_prepare_data():
    csv_path = os.path.join(os.path.dirname(__file__), "APL_Logistics.csv")
    csv_path = os.path.abspath(csv_path)
    df = pd.read_csv(csv_path, encoding="latin1")

    # Basic cleaning
    if "Customer Lname" in df.columns:
        df["Customer Lname"] = df["Customer Lname"].fillna("Unknown")
    if "Customer Zipcode" in df.columns:
        df["Customer Zipcode"] = df["Customer Zipcode"].fillna(0)
        df["Customer Zipcode"] = df["Customer Zipcode"].astype(int)

    # Filter invalid rows
    if "Sales" in df.columns:
        df = df[df["Sales"] > 0].copy()
    if "Order Item Total" in df.columns:
        df = df[df["Order Item Total"] > 0].copy()

    # Profit margin (your dataset already has ratio)
    if "Order Item Profit Ratio" in df.columns:
        df["Profit_Margin"] = df["Order Item Profit Ratio"] * 100

    return df


def _fmt_money(x: float) -> str:
    try:
        return f"${x:,.2f}"
    except Exception:
        return str(x)


def _fmt_pct(x: float) -> str:
    try:
        return f"{x:.2f}%"
    except Exception:
        return str(x)


def barh_with_labels(ax, y, x, color, xlabel, title):
    ax.barh(y, x, color=color)
    ax.set_xlabel(xlabel)
    ax.set_title(title)
    ax.grid(axis="x", linestyle="--", alpha=0.35)

    # value labels
    x_vals = np.array(x, dtype=float)
    x_max = np.nanmax(x_vals) if len(x_vals) else 1
    dx = 0.01 * x_max if x_max != 0 else 0.01

    for i, (yi, xv) in enumerate(zip(y, x)):
        if not np.isfinite(float(xv)):
            continue
        ha = "left" if float(xv) >= 0 else "right"
        offset = dx if float(xv) >= 0 else -dx
        ax.text(
            float(xv) + offset,
            i,
            _fmt_money(float(xv)) if "Profit" in xlabel or "Sales" in xlabel else f"{float(xv):,.2f}",
            va="center",
            ha=ha,
            fontsize=8,
        )


def barh_with_margin_labels(ax, y, margin, color, xlabel, title):
    ax.barh(y, margin, color=color)
    ax.set_xlabel(xlabel)
    ax.set_title(title)
    ax.grid(axis="x", linestyle="--", alpha=0.35)

    margin_vals = np.array(margin, dtype=float)
    x_max = np.nanmax(margin_vals) if len(margin_vals) else 1
    dx = 0.01 * x_max if x_max != 0 else 0.01

    for i, (yi, mv) in enumerate(zip(y, margin)):
        if not np.isfinite(float(mv)):
            continue
        ha = "left" if float(mv) >= 0 else "right"
        offset = dx if float(mv) >= 0 else -dx
        ax.text(
            float(mv) + offset,
            i,
            f"{float(mv):.2f}%",
            va="center",
            ha=ha,
            fontsize=8,
        )


st.title("APL Logistics Commercial Intelligence Dashboard")
st.write(
    "This dashboard provides key insights into profitability across products, categories, customers, and markets for APL Logistics."
)

st.markdown(
    "[📄 Strategic Recommendations Report](docs/Strategic_Recommendations_for_APL_Logistics.docx)",
    unsafe_allow_html=False,
)

try:
    df = load_and_prepare_data()
except FileNotFoundError:
    st.error("APL_Logistics.csv not found. Expected it at: data/APL_Logistics.csv")
    st.stop()

required_cols = [
    "Sales",
    "Order Profit Per Order",
    "Category Name",
    "Product Name",
    "Customer Id",
    "Order Item Profit Ratio",
    "Market",
    "Order Region",
    "Order Country",
    "Order Item Discount Rate",
]
missing = [c for c in required_cols if c not in df.columns]
if missing:
    st.error(f"Missing required columns in CSV: {missing}")
    st.stop()

# Recalculate key metrics
_total_revenue = df["Sales"].sum()
_total_profit = df["Order Profit Per Order"].sum()
_overall_profit_margin = (_total_profit / _total_revenue) * 100 if _total_revenue else 0

st.header("1. Overall Profitability Overview")
col1, col2, col3 = st.columns(3)
col1.metric("Total Revenue", f"${_total_revenue:,.2f}", help="Sum of Sales across all valid orders.")
col2.metric("Total Profit", f"${_total_profit:,.2f}", help="Sum of Order Profit Per Order across all valid orders.")
col3.metric(
    "Overall Profit Margin",
    f"{_overall_profit_margin:,.2f}%",
    help="Overall Profit Margin = Total Profit / Total Revenue.",
)

st.subheader("Distribution of Order Profit Per Order")
st.caption(
    "Shows how order-level profit is distributed. Look for the balance between positive vs negative profit to spot how often the business generates losses."
)

vals = df["Order Profit Per Order"].dropna()
neg_count = (vals < 0).sum()
neg_pct = (neg_count / len(vals)) * 100 if len(vals) else 0

fig, ax = plt.subplots(figsize=(10, 4.5))
ax.hist(vals, bins=50, color="#1f77b4", alpha=0.9, edgecolor="white", linewidth=0.7)
ax.set_title("Distribution of Order Profit Per Order")
ax.set_xlabel("Profit Per Order")
ax.set_ylabel("Number of Orders")
ax.grid(axis="y", linestyle="--", alpha=0.3)
st.pyplot(fig, use_container_width=True)

st.caption(f"Summary: {neg_pct:.2f}% of orders are loss-making (negative profit).")

negative_profit_orders_count = (df["Order Profit Per Order"] < 0).sum()
negative_profit_percentage = (
    (negative_profit_orders_count / len(df)) * 100 if len(df) else 0
)
st.info(
    f"**{negative_profit_percentage:.2f}%** of orders ({negative_profit_orders_count}) generated negative profit. "
    "Consider tightening discounting and reviewing loss-making customer/product segments."
)

st.header("2. Product & Category Profitability Analysis")

tab1, tab2 = st.tabs(["Category Profitability", "Product Profitability"])

category_profitability = df.groupby("Category Name").agg(
    Total_Sales=("Sales", "sum"),
    Total_Profit=("Order Profit Per Order", "sum"),
).reset_index()
category_profitability["Category_Margin"] = (
    category_profitability["Total_Profit"] / category_profitability["Total_Sales"]
) * 100
category_profitability_sorted_profit = category_profitability.sort_values(by="Total_Profit", ascending=False)
category_profitability_sorted_margin = category_profitability.sort_values(by="Category_Margin", ascending=False)

product_profitability = df.groupby("Product Name").agg(
    Total_Sales=("Sales", "sum"),
    Total_Profit=("Order Profit Per Order", "sum"),
).reset_index()
product_profitability["Product_Margin"] = (
    product_profitability["Total_Profit"] / product_profitability["Total_Sales"]
) * 100
product_profitability_sorted_profit = product_profitability.sort_values(by="Total_Profit", ascending=False)
product_profitability_sorted_margin = product_profitability.sort_values(by="Product_Margin", ascending=False)

with tab1:
    st.subheader("Category Profitability")
    col1_cat, col2_cat = st.columns(2)

    with col1_cat:
        st.markdown("**Top 10 Categories by Total Profit**")
        top_cat_profit = category_profitability_sorted_profit.head(10).copy()
        st.dataframe(top_cat_profit)

        fig, ax = plt.subplots(figsize=(6.2, 4.2))
        y = top_cat_profit["Category Name"].iloc[::-1].tolist()
        x = top_cat_profit["Total_Profit"].iloc[::-1].tolist()
        barh_with_labels(ax, y=y, x=x, color="#1f77b4", xlabel="Total Profit", title="Top 10 Categories by Total Profit")
        st.pyplot(fig, use_container_width=True)

    with col2_cat:
        st.markdown("**Top 10 Categories by Profit Margin**")
        top_cat_margin = category_profitability_sorted_margin.head(10).copy()
        st.dataframe(top_cat_margin)

        fig, ax = plt.subplots(figsize=(6.2, 4.2))
        y = top_cat_margin["Category Name"].iloc[::-1].tolist()
        x = top_cat_margin["Category_Margin"].iloc[::-1].tolist()
        barh_with_margin_labels(ax, y=y, margin=x, color="#ff7f0e", xlabel="Profit Margin (%)", title="Top 10 Categories by Profit Margin")
        st.pyplot(fig, use_container_width=True)

with tab2:
    st.subheader("Product Profitability")
    col1_prod, col2_prod = st.columns(2)

    with col1_prod:
        st.markdown("**Top 10 Products by Total Profit**")
        top_prod_profit = product_profitability_sorted_profit.head(10).copy()
        st.dataframe(top_prod_profit)

        fig, ax = plt.subplots(figsize=(6.2, 4.2))
        y = top_prod_profit["Product Name"].iloc[::-1].tolist()
        x = top_prod_profit["Total_Profit"].iloc[::-1].tolist()
        barh_with_labels(ax, y=y, x=x, color="#1f77b4", xlabel="Total Profit", title="Top 10 Products by Total Profit")
        st.pyplot(fig, use_container_width=True)

    with col2_prod:
        st.markdown("**Top 10 Products by Profit Margin**")
        top_prod_margin = product_profitability_sorted_margin.head(10).copy()
        st.dataframe(top_prod_margin)

        fig, ax = plt.subplots(figsize=(6.2, 4.2))
        y = top_prod_margin["Product Name"].iloc[::-1].tolist()
        x = top_prod_margin["Product_Margin"].iloc[::-1].tolist()
        barh_with_margin_labels(ax, y=y, margin=x, color="#ff7f0e", xlabel="Profit Margin (%)", title="Top 10 Products by Profit Margin")
        st.pyplot(fig, use_container_width=True)

st.header("3. Customer Contribution Analysis")
customer_profitability = df.groupby("Customer Id").agg(
    Total_Sales=("Sales", "sum"),
    Total_Profit=("Order Profit Per Order", "sum"),
).reset_index()
customer_profitability["Customer_Profit_Margin"] = (
    customer_profitability["Total_Profit"] / customer_profitability["Total_Sales"]
) * 100

high_value_threshold = customer_profitability["Total_Profit"].quantile(0.75)
medium_value_threshold = customer_profitability["Total_Profit"].quantile(0.25)


def assign_customer_segment(profit: float) -> str:
    if profit >= high_value_threshold:
        return "High-Value"
    if profit > medium_value_threshold:
        return "Medium-Value"
    if profit >= 0:
        return "Low-Value"
    return "Loss-Making"


customer_profitability["Customer_Segment"] = customer_profitability["Total_Profit"].apply(assign_customer_segment)

order = ["High-Value", "Medium-Value", "Low-Value", "Loss-Making"]
seg_counts = (
    customer_profitability.groupby("Customer_Segment")
    .size()
    .reindex(order)
    .fillna(0)
    .reset_index(name="Customer_Count")
)

fig, ax = plt.subplots(figsize=(8, 4.4))
ax.bar(seg_counts["Customer_Segment"], seg_counts["Customer_Count"], color="#1f77b4", alpha=0.95)
ax.set_title("Distribution of Customers by Profit Segment")
ax.set_xlabel("Customer Segment")
ax.set_ylabel("Number of Customers")
ax.grid(axis="y", linestyle="--", alpha=0.3)

for i, v in enumerate(seg_counts["Customer_Count"]):
    ax.text(i, v, str(int(v)), ha="center", va="bottom", fontsize=9)

st.pyplot(fig, use_container_width=True)

seg_avg = customer_profitability.groupby("Customer_Segment")["Total_Profit"].mean().reset_index()
seg_avg["Customer_Segment"] = pd.Categorical(seg_avg["Customer_Segment"], categories=order, ordered=True)
seg_avg = seg_avg.sort_values("Customer_Segment")

fig, ax = plt.subplots(figsize=(8, 4.4))
ax.bar(seg_avg["Customer_Segment"], seg_avg["Total_Profit"], color="#ff7f0e", alpha=0.95)
ax.set_title("Average Profit per Customer Segment")
ax.set_xlabel("Customer Segment")
ax.set_ylabel("Average Profit")
ax.grid(axis="y", linestyle="--", alpha=0.3)

for i, v in enumerate(seg_avg["Total_Profit"]):
    ax.text(i, v, _fmt_money(float(v)), ha="center", va="bottom", fontsize=9, rotation=0)

st.pyplot(fig, use_container_width=True)

st.header("4. Discount Impact Diagnostics")
non_discounted_margin = df[df["Order Item Discount Rate"] == 0]["Profit_Margin"].mean()
discounted_margin = df[df["Order Item Discount Rate"] > 0]["Profit_Margin"].mean()
st.markdown(
    f"- Average Profit Margin for **Non-Discounted Items**: **{non_discounted_margin:.2f}%**"
)
st.markdown(
    f"- Average Profit Margin for **Discounted Items**: **{discounted_margin:.2f}%**"
)

discount_impact = (
    df.groupby("Order Item Discount Rate")["Profit_Margin"].mean().reset_index().sort_values("Order Item Discount Rate")
)

fig, ax = plt.subplots(figsize=(10, 4.6))
ax.plot(
    discount_impact["Order Item Discount Rate"],
    discount_impact["Profit_Margin"],
    color="#1f77b4",
    marker="o",
    linewidth=2,
    markersize=5,
)
ax.axhline(0, color="red", linestyle="--", linewidth=1)
ax.set_title("Average Profit Margin by Order Item Discount Rate")
ax.set_xlabel("Order Item Discount Rate")
ax.set_ylabel("Avg Profit Margin (%)")
ax.grid(axis="both", linestyle="--", alpha=0.3)

# point labels (small)
for x, y in zip(discount_impact["Order Item Discount Rate"], discount_impact["Profit_Margin"]):
    ax.text(float(x), float(y), f"{float(y):.1f}%", fontsize=8, ha="center", va="bottom")

st.pyplot(fig, use_container_width=True)

st.header("5. Market & Regional Profit Analysis")

tab_geo1, tab_geo2, tab_geo3 = st.tabs(["Market Profitability", "Region Profitability", "Country Profitability"])

market_profitability = df.groupby("Market").agg(
    Total_Sales=("Sales", "sum"),
    Total_Profit=("Order Profit Per Order", "sum"),
).reset_index()
market_profitability["Market_Margin"] = (
    market_profitability["Total_Profit"] / market_profitability["Total_Sales"]
) * 100
market_profitability_sorted_profit = market_profitability.sort_values(by="Total_Profit", ascending=False)

region_profitability = df.groupby("Order Region").agg(
    Total_Sales=("Sales", "sum"),
    Total_Profit=("Order Profit Per Order", "sum"),
).reset_index()
region_profitability["Region_Margin"] = (
    region_profitability["Total_Profit"] / region_profitability["Total_Sales"]
) * 100
region_profitability_sorted_profit = region_profitability.sort_values(by="Total_Profit", ascending=False)

country_profitability = df.groupby("Order Country").agg(
    Total_Sales=("Sales", "sum"),
    Total_Profit=("Order Profit Per Order", "sum"),
).reset_index()
country_profitability["Country_Margin"] = (
    country_profitability["Total_Profit"] / country_profitability["Total_Sales"]
) * 100
country_profitability_sorted_profit = country_profitability.sort_values(by="Total_Profit", ascending=False)
country_profitability_sorted_margin = country_profitability.sort_values(by="Country_Margin", ascending=False)

with tab_geo1:
    st.subheader("Market Profitability")
    st.dataframe(market_profitability_sorted_profit)

    fig, ax = plt.subplots(figsize=(10, 5))
    top = market_profitability_sorted_profit.copy()
    # show all markets but keep it readable
    y = top["Market"].iloc[::-1].tolist()
    x = top["Total_Profit"].iloc[::-1].tolist()
    barh_with_labels(ax, y=y, x=x, color="#1f77b4", xlabel="Total Profit", title="Total Profit by Market")
    st.pyplot(fig, use_container_width=True)

with tab_geo2:
    st.subheader("Regional Profitability")
    st.dataframe(region_profitability_sorted_profit)

    fig, ax = plt.subplots(figsize=(10, 5))
    top = region_profitability_sorted_profit.copy()
    y = top["Order Region"].iloc[::-1].tolist()
    x = top["Total_Profit"].iloc[::-1].tolist()
    barh_with_labels(ax, y=y, x=x, color="#2ca02c", xlabel="Total Profit", title="Total Profit by Order Region")
    st.pyplot(fig, use_container_width=True)

with tab_geo3:
    st.subheader("Country Profitability")
    col_country1, col_country2 = st.columns(2)

    with col_country1:
        st.markdown("**Top 10 Countries by Total Profit**")
        top_profit = country_profitability_sorted_profit.head(10).copy()
        st.dataframe(top_profit)

        fig, ax = plt.subplots(figsize=(6.4, 4.6))
        y = top_profit["Order Country"].iloc[::-1].tolist()
        x = top_profit["Total_Profit"].iloc[::-1].tolist()
        barh_with_labels(ax, y=y, x=x, color="#1f77b4", xlabel="Total Profit", title="Top 10 Countries by Total Profit")
        st.pyplot(fig, use_container_width=True)

    with col_country2:
        st.markdown("**Top 10 Countries by Profit Margin**")
        top_margin = country_profitability_sorted_margin.head(10).copy()
        st.dataframe(top_margin)

        fig, ax = plt.subplots(figsize=(6.4, 4.6))
        y = top_margin["Order Country"].iloc[::-1].tolist()
        x = top_margin["Country_Margin"].iloc[::-1].tolist()
        barh_with_margin_labels(ax, y=y, margin=x, color="#ff7f0e", xlabel="Profit Margin (%)", title="Top 10 Countries by Profit Margin")
        st.pyplot(fig, use_container_width=True)

