import os
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go



st.set_page_config(layout="wide", page_title="APL Logistics Commercial Intelligence Dashboard")


@st.cache_data(show_spinner=False)
def load_and_prepare_data():
    csv_path = os.path.join(os.path.dirname(__file__), "..", "data", "APL_Logistics.csv")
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

st.title("APL Logistics Commercial Intelligence Dashboard")

st.write(
    "This dashboard provides key insights into profitability across products, categories, customers, and markets for APL Logistics."
)

# Header link to the strategic recommendations report
st.markdown(
    "[📄 Strategic Recommendations Report](docs/Strategic_Recommendations_for_APL_Logistics.docx)",
    unsafe_allow_html=False,
)

try:


    df = load_and_prepare_data()

except FileNotFoundError:
    st.error("APL_Logistics.csv not found. Expected it at: data/APL_Logistics.csv")
    st.stop()

# Recalculate key metrics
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

total_revenue = df["Sales"].sum()
total_profit = df["Order Profit Per Order"].sum()
overall_profit_margin = (total_profit / total_revenue) * 100 if total_revenue else 0

st.header("1. Overall Profitability Overview")
col1, col2, col3 = st.columns(3)
col1.metric("Total Revenue", f"${total_revenue:,.2f}", help="Sum of Sales across all valid orders.")
col2.metric("Total Profit", f"${total_profit:,.2f}", help="Sum of Order Profit Per Order across all valid orders.")
col3.metric(
    "Overall Profit Margin",
    f"{overall_profit_margin:,.2f}%",
    help="Overall Profit Margin = Total Profit / Total Revenue.",
)

st.subheader("Distribution of Order Profit Per Order")
st.caption(
    "Shows how order-level profit is distributed. Look for the balance between positive vs negative profit to spot how often the business generates losses."
)
vals = df["Order Profit Per Order"].dropna()
neg_count = (vals < 0).sum()
neg_pct = (neg_count / len(vals)) * 100 if len(vals) else 0


hist = go.Histogram(
    x=vals,
    nbinsx=50,
    marker=dict(color="#1f77b4"),
    hovertemplate=(
        "Profit per order bin: %{xbin.start} - %{xbin.end}<br>"
        "Orders: %{y}<extra></extra>"
    ),
)

fig = go.Figure(data=[hist])
fig.update_layout(
    title="Distribution of Order Profit Per Order",
    xaxis_title="Profit Per Order",
    yaxis_title="Number of Orders",
)
st.plotly_chart(fig, use_container_width=True)

st.caption(
    f"Summary: {neg_pct:.2f}% of orders are loss-making (negative profit)."
)


negative_profit_orders_count = (df["Order Profit Per Order"] < 0).sum()
negative_profit_percentage = (negative_profit_orders_count / len(df)) * 100 if len(df) else 0
st.info(
    f"**{negative_profit_percentage:.2f}%** of orders ({negative_profit_orders_count}) generated negative profit. Consider tightening discounting and reviewing loss-making customer/product segments."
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
category_profitability_sorted_profit = category_profitability.sort_values(
    by="Total_Profit", ascending=False
)
category_profitability_sorted_margin = category_profitability.sort_values(
    by="Category_Margin", ascending=False
)

product_profitability = df.groupby("Product Name").agg(
    Total_Sales=("Sales", "sum"),
    Total_Profit=("Order Profit Per Order", "sum"),
).reset_index()
product_profitability["Product_Margin"] = (
    product_profitability["Total_Profit"] / product_profitability["Total_Sales"]
) * 100
product_profitability_sorted_profit = product_profitability.sort_values(
    by="Total_Profit", ascending=False
)
product_profitability_sorted_margin = product_profitability.sort_values(
    by="Product_Margin", ascending=False
)

with tab1:
    st.subheader("Category Profitability")

    col1_cat, col2_cat = st.columns(2)
    with col1_cat:
        st.markdown("**Top 10 Categories by Total Profit**")
        st.dataframe(category_profitability_sorted_profit.head(10))
        top_cat_profit = category_profitability_sorted_profit.head(10)
        fig_cat_profit = px.bar(
            top_cat_profit,
            x="Total_Profit",
            y="Category Name",
            orientation="h",
            color_discrete_sequence=["#1f77b4"],
            hover_data={
                "Total_Sales": ":,.0f",
                "Category_Margin": ":.2f",
                "Total_Profit": ":,.2f",
                "Category Name": True,
            },
        )
        fig_cat_profit.update_layout(title="Top 10 Categories by Total Profit", showlegend=False)
        st.plotly_chart(fig_cat_profit, use_container_width=True)


    with col2_cat:
        st.markdown("**Top 10 Categories by Profit Margin**")
        st.dataframe(category_profitability_sorted_margin.head(10))
        top_cat_margin = category_profitability_sorted_margin.head(10)
        fig_cat_margin = px.bar(
            top_cat_margin,
            x="Category_Margin",
            y="Category Name",
            orientation="h",
            color_discrete_sequence=["#ff7f0e"],
            hover_data={
                "Total_Sales": ":,.0f",
                "Category_Margin": ":.2f",
                "Total_Profit": ":,.2f",
                "Category Name": True,
            },
        )
        fig_cat_margin.update_layout(title="Top 10 Categories by Profit Margin", showlegend=False)
        st.plotly_chart(fig_cat_margin, use_container_width=True)


with tab2:
    st.subheader("Product Profitability")

    col1_prod, col2_prod = st.columns(2)
    with col1_prod:
        st.markdown("**Top 10 Products by Total Profit**")
        st.dataframe(product_profitability_sorted_profit.head(10))
        top_prod_profit = product_profitability_sorted_profit.head(10)
        fig_prod_profit = px.bar(
            top_prod_profit,
            x="Total_Profit",
            y="Product Name",
            orientation="h",
            color_discrete_sequence=["#1f77b4"],
            hover_data={
                "Total_Sales": ":,.0f",
                "Product_Margin": ":.2f",
                "Total_Profit": ":,.2f",
                "Product Name": True,
            },
        )
        fig_prod_profit.update_layout(title="Top 10 Products by Total Profit", showlegend=False)
        st.plotly_chart(fig_prod_profit, use_container_width=True)

    with col2_prod:
        st.markdown("**Top 10 Products by Profit Margin**")
        st.dataframe(product_profitability_sorted_margin.head(10))
        top_prod_margin = product_profitability_sorted_margin.head(10)
        fig_prod_margin = px.bar(
            top_prod_margin,
            x="Product_Margin",
            y="Product Name",
            orientation="h",
            color_discrete_sequence=["#ff7f0e"],
            hover_data={
                "Total_Sales": ":,.0f",
                "Product_Margin": ":.2f",
                "Total_Profit": ":,.2f",
                "Product Name": True,
            },
        )
        fig_prod_margin.update_layout(title="Top 10 Products by Profit Margin", showlegend=False)
        st.plotly_chart(fig_prod_margin, use_container_width=True)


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

customer_profitability["Customer_Segment"] = customer_profitability["Total_Profit"].apply(
    assign_customer_segment
)

order = ["High-Value", "Medium-Value", "Low-Value", "Loss-Making"]
seg_counts = (
    customer_profitability.groupby("Customer_Segment")
    .size()
    .reindex(order)
    .fillna(0)
    .reset_index(name="Customer_Count")
)

fig_cust_seg = go.Figure(
    data=[
        go.Bar(
            x=seg_counts["Customer_Segment"],
            y=seg_counts["Customer_Count"],
            marker=dict(color="#1f77b4"),
            hovertemplate=(
                "Segment: %{x}<br>"
                "Customers: %{y}<extra></extra>"
            ),
        )
    ]
)
fig_cust_seg.update_layout(
    title="Distribution of Customers by Profit Segment",
    xaxis_title="Customer Segment",
    yaxis_title="Number of Customers",
)
st.plotly_chart(fig_cust_seg, use_container_width=True)

seg_avg = customer_profitability.groupby("Customer_Segment")["Total_Profit"].mean().reset_index()
seg_avg["Customer_Segment"] = pd.Categorical(seg_avg["Customer_Segment"], categories=order, ordered=True)
seg_avg = seg_avg.sort_values("Customer_Segment")

fig_avg_profit = go.Figure(
    data=[
        go.Bar(
            x=seg_avg["Customer_Segment"],
            y=seg_avg["Total_Profit"],
            marker=dict(color="#ff7f0e"),
            hovertemplate=(
                "Segment: %{x}<br>"
                "Avg Profit per Customer: %{y:$,.2f}<extra></extra>"
            ),
        )
    ]
)
fig_avg_profit.update_layout(
    title="Average Profit per Customer Segment",
    xaxis_title="Customer Segment",
    yaxis_title="Average Profit",
)
st.plotly_chart(fig_avg_profit, use_container_width=True)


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
    df.groupby("Order Item Discount Rate")["Profit_Margin"].mean().reset_index()
)
discount_impact = discount_impact.sort_values("Order Item Discount Rate")

fig_discount = go.Figure(
    data=[
        go.Scatter(
            x=discount_impact["Order Item Discount Rate"],
            y=discount_impact["Profit_Margin"],
            mode="lines+markers",
            line=dict(color="#1f77b4"),
            marker=dict(size=8),
            hovertemplate=(
                "Discount rate: %{x:.2%}<br>"
                "Avg profit margin: %{y:.2f}%<extra></extra>"
            ),
            name="Avg profit margin",
        )
    ]
)

fig_discount.add_hline(y=0, line_dash="dash", line_color="red", line_width=1)
fig_discount.update_layout(
    title="Average Profit Margin by Order Item Discount Rate",
    xaxis_title="Order Item Discount Rate",
    yaxis_title="Avg Profit Margin (%)",
)
st.plotly_chart(fig_discount, use_container_width=True)


st.header("5. Market & Regional Profit Analysis")
tab_geo1, tab_geo2, tab_geo3 = st.tabs(["Market Profitability", "Region Profitability", "Country Profitability"])

market_profitability = df.groupby("Market").agg(
    Total_Sales=("Sales", "sum"),
    Total_Profit=("Order Profit Per Order", "sum"),
).reset_index()
market_profitability["Market_Margin"] = (
    market_profitability["Total_Profit"] / market_profitability["Total_Sales"]
) * 100
market_profitability_sorted_profit = market_profitability.sort_values(
    by="Total_Profit", ascending=False
)

region_profitability = df.groupby("Order Region").agg(
    Total_Sales=("Sales", "sum"),
    Total_Profit=("Order Profit Per Order", "sum"),
).reset_index()
region_profitability["Region_Margin"] = (
    region_profitability["Total_Profit"] / region_profitability["Total_Sales"]
) * 100
region_profitability_sorted_profit = region_profitability.sort_values(
    by="Total_Profit", ascending=False
)

country_profitability = df.groupby("Order Country").agg(
    Total_Sales=("Sales", "sum"),
    Total_Profit=("Order Profit Per Order", "sum"),
).reset_index()
country_profitability["Country_Margin"] = (
    country_profitability["Total_Profit"] / country_profitability["Total_Sales"]
) * 100
country_profitability_sorted_profit = country_profitability.sort_values(
    by="Total_Profit", ascending=False
)
country_profitability_sorted_margin = country_profitability.sort_values(
    by="Country_Margin", ascending=False
)

with tab_geo1:
    st.subheader("Market Profitability")
    st.dataframe(market_profitability_sorted_profit)

    fig_market = px.bar(
        market_profitability_sorted_profit,
        x="Total_Profit",
        y="Market",
        orientation="h",
        hover_data={
            "Total_Sales": ":,.0f",
            "Total_Profit": ":,.2f",
            "Market_Margin": ":.2f",
            "Market": True,
        },
        color_discrete_sequence=["#1f77b4"],
    )
    fig_market.update_traces(
        hovertemplate=(
            "Market: %{y}<br>"
            "Total Sales: %{customdata[0]:$,}<br>"
            "Total Profit: %{customdata[1]:$,}<br>"
            "Profit Margin: %{customdata[2]:.2f}%<extra></extra>"
        )
    )
    fig_market.update_layout(title="Total Profit by Market", showlegend=False)
    st.plotly_chart(fig_market, use_container_width=True)

with tab_geo2:
    st.subheader("Regional Profitability")
    st.dataframe(region_profitability_sorted_profit)

    fig_region = px.bar(
        region_profitability_sorted_profit,
        x="Total_Profit",
        y="Order Region",
        orientation="h",
        hover_data={
            "Total_Sales": ":,.0f",
            "Total_Profit": ":,.2f",
            "Region_Margin": ":.2f",
            "Order Region": True,
        },
        color_discrete_sequence=["#2ca02c"],
    )
    fig_region.update_traces(
        hovertemplate=(
            "Region: %{y}<br>"
            "Total Sales: %{customdata[0]:$,}<br>"
            "Total Profit: %{customdata[1]:$,}<br>"
            "Profit Margin: %{customdata[2]:.2f}%<extra></extra>"
        )
    )
    fig_region.update_layout(title="Total Profit by Order Region", showlegend=False)
    st.plotly_chart(fig_region, use_container_width=True)

with tab_geo3:
    st.subheader("Country Profitability")
    col_country1, col_country2 = st.columns(2)

    with col_country1:
        st.markdown("**Top 10 Countries by Total Profit**")
        top_countries_profit = country_profitability_sorted_profit.head(10)
        st.dataframe(top_countries_profit)

        fig_country_profit = px.bar(
            top_countries_profit,
            x="Total_Profit",
            y="Order Country",
            orientation="h",
            hover_data={
                "Total_Sales": ":,.0f",
                "Total_Profit": ":,.2f",
                "Country_Margin": ":.2f",
                "Order Country": True,
            },
            color_discrete_sequence=["#1f77b4"],
        )
        fig_country_profit.update_traces(
            hovertemplate=(
                "Country: %{y}<br>"
                "Total Sales: %{customdata[0]:$,}<br>"
                "Total Profit: %{customdata[1]:$,}<br>"
                "Profit Margin: %{customdata[2]:.2f}%<extra></extra>"
            )
        )
        fig_country_profit.update_layout(title="Top 10 Countries by Total Profit", showlegend=False)
        st.plotly_chart(fig_country_profit, use_container_width=True)

    with col_country2:
        st.markdown("**Top 10 Countries by Profit Margin**")
        top_countries_margin = country_profitability_sorted_margin.head(10)
        st.dataframe(top_countries_margin)

        fig_country_margin = px.bar(
            top_countries_margin,
            x="Country_Margin",
            y="Order Country",
            orientation="h",
            hover_data={
                "Total_Sales": ":,.0f",
                "Total_Profit": ":,.2f",
                "Country_Margin": ":.2f",
                "Order Country": True,
            },
            color_discrete_sequence=["#ff7f0e"],
        )
        fig_country_margin.update_traces(
            hovertemplate=(
                "Country: %{y}<br>"
                "Total Sales: %{customdata[0]:$,}<br>"
                "Total Profit: %{customdata[1]:$,}<br>"
                "Profit Margin: %{customdata[2]:.2f}%<extra></extra>"
            )
        )
        fig_country_margin.update_layout(title="Top 10 Countries by Profit Margin", showlegend=False)
        st.plotly_chart(fig_country_margin, use_container_width=True)


