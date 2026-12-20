import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path
from datetime import date, timedelta
import math

st.set_page_config(
    page_title="FreshStart",
    page_icon="🌍",
    layout="wide"
)

st.title("🌍 FreshStart")
st.subheader("A fresh start for your food")
st.write("Track your food waste and prevent it with AI!")
st.write("food waste prevention platform that helps stores " \
"predict product demand, monitor expiration dates, "
"and make smarter purchasing decisions to reduce food waste")

# 2. SAMPLE DATA

DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)

FILE_PATH = DATA_DIR / "products.csv"

SALES_FILE = DATA_DIR / "sales.csv"

SALES_COLUMNS = [
"Date",
"Product",
"Quantity Sold"
]

def load_sales():
    if SALES_FILE.exists() and SALES_FILE.stat().st_size > 0:
        return pd.read_csv(SALES_FILE)

    return pd.DataFrame(columns=SALES_COLUMNS)


def save_sales(data):
    data.to_csv(SALES_FILE, index=False)


if "sales" not in st.session_state:
    st.session_state.sales = load_sales()

COLUMNS = [
"Product",
"Category",
"Purchased",
"Sold",
"Wasted",
"Purchase Date",
"Expiration Date",
"Purchase Price",
"Selling Price"
]

def load_data():
    if FILE_PATH.exists() and FILE_PATH.stat().st_size > 0:
        data = pd.read_csv(FILE_PATH)

        # Remove completely identical rows
        data = data.drop_duplicates()

        return data

    return pd.DataFrame(columns=COLUMNS)


def save_data(data):
    data.to_csv(FILE_PATH, index=False)


if "products" not in st.session_state:
    st.session_state.products = load_data()


df = st.session_state.products

# 3. CALCULATIONS

total_purchased = df["Purchased"].sum()
total_sold = df["Sold"].sum()
total_wasted = df["Wasted"].sum()

remaining = total_purchased - total_sold - total_wasted

# 4. SIDEBAR

st.sidebar.write("Food Waste Management")

page = st.sidebar.radio(
"Navigation",
[
"Dashboard",
"Inventory",
"Sales Log",
"AI Predictions"
]
)

# 5. DASHBOARD

if page == "Dashboard":

    st.divider()

    if total_purchased > 0:
        waste_rate = (total_wasted / total_purchased) * 100
    else:
        waste_rate = 0

    st.subheader("Store Overview")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
    "Products Purchased",
    f"{total_purchased:,}"
    )

    col2.metric(
    "Products Sold",
    f"{total_sold:,}"
    )

    col3.metric(
    "Products Wasted",
    f"{total_wasted:,}"
    )

    col4.metric(
    "Waste Rate",
    f"{waste_rate:.1f}%"
    )   

    st.divider()
    st.subheader("Product Sales Analysis")

    fig_sales = px.bar(
    df,
    x="Product",
    y=["Purchased", "Sold", "Wasted"],
    barmode="group",
    title="Purchased vs Sold vs Wasted",
    color_discrete_sequence=[
    "#A8D5BA",
    "#2E8B57",
    "#E58B78"
    ]
    )

    st.plotly_chart(
    fig_sales,
    use_container_width=True
    )

    st.subheader("Product Distribution")

    for col in ["Purchased", "Sold", "Wasted"]:
        df[col] = pd.to_numeric(
            df[col],
            errors="coerce"
        ).fillna(0)

        df[col] = df[col].clip(lower=0)

    df["Expiration Date"] = pd.to_datetime(
        df["Expiration Date"], errors="coerce"
    )

    today = pd.Timestamp.today().normalize()

    df["Expired"] = (
        df["Purchased"] - df["Sold"] - df["Wasted"]
    ).clip(lower=0)

    expired_quantity = df.loc[
        df["Expiration Date"] < today,
        "Expired"
    ].sum()

    total_purchased = df["Purchased"].sum()
    total_sold = df["Sold"].sum()
    total_wasted = df["Wasted"].sum()

    remaining = max(
        0,
        total_purchased - total_sold
        - total_wasted - expired_quantity
    )

    for col in ["Purchased", "Sold", "Wasted"]:
        df[col] = pd.to_numeric(
            df[col],
            errors="coerce"
        ).fillna(0)

        df[col] = df[col].clip(lower=0)

    distribution = pd.DataFrame({
        "Status": [
            "Sold",
            "Wasted",
            "Expired",
            "Remaining"
        ],
        "Quantity": [
            total_sold,
            total_wasted,
            expired_quantity,
            remaining
        ]
    })

    fig_pie = px.pie(
        distribution,
        names="Status",
        values="Quantity",
        hole=0.45,
        color="Status",
        color_discrete_map={
            "Sold": "#2E8B57",
            "Wasted": "#E58B78",
            "Expired": "#C0392B",
            "Remaining": "#A8D5BA"
        }
    )

    st.plotly_chart(
        fig_pie,
        use_container_width=True
    )


    st.divider()

# SUMMARY

st.subheader("Quick Insights")

st.info(
f"Your store purchased {total_purchased} products "
f"and wasted {total_wasted} products."
)

st.success(
f"{remaining} products are currently "
"classified as remaining stock."
)

# 6. INVENTORY PAGE

if page == "Inventory":

    st.title("Inventory")
    st.write("Manage your product inventory.")

    st.subheader("➕ Add New Product")

    with st.form("add_product_form"):

        col1, col2 = st.columns(2)

        with col1:
            product = st.text_input("Product Name")

            category = st.selectbox(
                "Category",
                ["Fruits", "Vegetables", "Dairy",
                 "Meat", "Bakery", "Other"]
            )

            purchased = st.number_input(
                "Quantity Purchased",
                min_value=1,
                step=1
            )

            purchase_date = st.date_input(
                "Purchase Date",
                value=date.today()
            )

            expiration_date = st.date_input(
                "Expiration Date",
                value=date.today() + timedelta(days=7)
            )

        with col2:
            purchase_price = st.number_input(
                "Purchase Price",
                min_value=0.0,
                step=0.1
            )

            selling_price = st.number_input(
                "Selling Price",
                min_value=0.0,
                step=0.1
            )

        product_submitted = st.form_submit_button(
            "Add Product",
            use_container_width=True
        )

    if product_submitted:

        if not product.strip():
            st.error("Please enter a product name.")

        elif expiration_date < purchase_date:
            st.error("Expiration date cannot be before purchase date.")

        else:

            existing = st.session_state.products.copy()

            duplicate = (
                (existing["Product"].fillna("").str.strip().str.lower()
                 == product.strip().lower())
                &
                (existing["Purchase Date"].astype(str)
                 == str(purchase_date))
                &
                (existing["Expiration Date"].astype(str)
                 == str(expiration_date))
            )

            if duplicate.any():

                st.warning("This product batch already exists.")

            else:

                new_product = {
                    "Product": product.strip(),
                    "Category": category,
                    "Purchased": int(purchased),
                    "Sold": 0,
                    "Wasted": 0,
                    "Purchase Date": str(purchase_date),
                    "Expiration Date": str(expiration_date),
                    "Purchase Price": purchase_price,
                    "Selling Price": selling_price
                }

                updated_products = pd.concat(
                    [existing, pd.DataFrame([new_product])],
                    ignore_index=True
                )

                st.session_state.products = updated_products
                save_data(updated_products)

                st.success(f"{product} added successfully!")
                st.rerun()

    st.divider()

    st.subheader("📋 Current Inventory")

    st.dataframe(
        st.session_state.products,
        use_container_width=True,
        hide_index=True
    )


# 7. SALES LOG

elif page == "Sales Log":

    st.title("💰 Sales Log")
    st.write("Record daily product sales.")

    df = st.session_state.products

    if df.empty:

        st.warning("Please add products in Inventory first.")

    else:

        product_options = sorted(
            df["Product"].dropna().unique().tolist()
        )

        st.subheader("Record a Sale")

        with st.form("sales_form"):

            selected_product = st.selectbox(
                "Select Product",
                product_options
            )

            sale_date = st.date_input(
                "Sale Date",
                value=date.today(),
                max_value=date.today()
            )

            quantity_sold = st.number_input(
                "Quantity Sold",
                min_value=1,
                step=1
            )

            sale_submitted = st.form_submit_button(
                "Save Sale",
                use_container_width=True
            )

        if sale_submitted:

            already_sold = st.session_state.sales.loc[
                st.session_state.sales["Product"] == selected_product,
                "Quantity Sold"
            ].sum()

            product_rows = st.session_state.products[
                st.session_state.products["Product"] == selected_product
            ]

            available_stock = (
                product_rows["Purchased"].sum()
                - product_rows["Wasted"].sum()
                - already_sold
            )

            if quantity_sold > available_stock:

                st.error(
                    f"Not enough stock! Available: {available_stock}"
                )

            else:

                new_sale = {
                    "Date": str(sale_date),
                    "Product": selected_product,
                    "Quantity Sold": int(quantity_sold)
                }

                updated_sales = pd.concat(
                    [
                        st.session_state.sales,
                        pd.DataFrame([new_sale])
                    ],
                    ignore_index=True
                )

                st.session_state.sales = updated_sales
                save_sales(updated_sales)

                st.success("Sale recorded successfully!")
                st.rerun()

    st.divider()

    st.subheader("📋 Sales History")

    if not st.session_state.sales.empty:

        st.dataframe(
            st.session_state.sales,
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info("No sales recorded yet.")

if page == "AI Predictions":
    st.title("AI Predictions")

    st.write(
    "Our prediction system will help "
    "your store reduce food waste."
    )


    st.divider()

    products = st.session_state.products
    sales = st.session_state.sales.copy()

    if products.empty:
        st.warning(
            "Add products to Inventory first."
        )

    elif sales.empty:
        st.info(
            "There is not enough sales history yet. "
            "Go to Sales Log and record daily sales."
        )

    else:

        # FORECAST SETTINGS

        st.subheader("Forecast Settings")

        forecast_days = st.slider(
            "Forecast period (days)",
            min_value=1,
            max_value=14,
            value=7
        )

        # SELECT PRODUCT

        product_options = sorted(
            products["Product"].dropna().unique().tolist()
        )

        selected_product = st.selectbox(
            "Choose a product",
            product_options
        )

        # FILTER SALES

        sales["Date"] = pd.to_datetime(sales["Date"])
        sales["Quantity Sold"] = pd.to_numeric(
            sales["Quantity Sold"]
        )

        product_sales = sales[
            sales["Product"] == selected_product
        ].copy()

        today = pd.Timestamp.today().normalize()

        product_sales = product_sales[
            product_sales["Date"] <= today
        ]

        # CURRENT STOCK

        product_inventory = products[
            products["Product"] == selected_product
        ]

        purchased = pd.to_numeric(
            product_inventory["Purchased"]
        ).sum()

        wasted = pd.to_numeric(
            product_inventory["Wasted"]
        ).sum()

        total_sold = product_sales[
            "Quantity Sold"
        ].sum()

        current_stock = max(
            0,
            purchased - wasted - total_sold
        )

        if product_sales.empty:

            st.warning(
                "No valid sales history for this product. "
                "Record sales before generating a forecast."
            )

        else:

            # DAILY SALES ANALYSIS

            daily_sales = (
                product_sales
                .groupby("Date")["Quantity Sold"]
                .sum()
                .sort_index()
            )

            first_date = max(
                daily_sales.index.min(),
                today - pd.Timedelta(days=6)
            )

            date_range = pd.date_range(
                start=first_date,
                end=today,
                freq="D"
            )

            daily_sales = daily_sales.reindex(
                date_range,
                fill_value=0
            )

            average_daily_sales = daily_sales.mean()

            # DEMAND FORECAST

            predicted_demand = (
                average_daily_sales * forecast_days
            )

            # 10% BUFFER FOR UNEXPECTED DEMAND

            recommended_stock = (
                predicted_demand * 1.10
            )

            recommended_purchase = max(
    0,
    math.ceil(
        recommended_stock - current_stock
    )
)

            # RESULTS

            st.divider()

            st.subheader("Forecast Results")

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Average Daily Sales",
                f"{average_daily_sales:.1f}"
            )

            col2.metric(
                "Predicted Demand",
                f"{predicted_demand:.1f}"
            )

            col3.metric(
                "Current Stock",
                int(current_stock)
            )

            st.divider()

            st.subheader("Purchase Recommendation")

            if recommended_purchase > 0:

                st.success(
                    f"Recommended purchase: "
                    f"{recommended_purchase} units of "
                    f"{selected_product}."
                )

            else:

                st.info(
                    f"Your current stock is sufficient "
                    f"for the next {forecast_days} days "
                    "according to this forecast."
                )

            st.caption(
                "The recommendation includes a 10% "
                "demand buffer."
            )

            # SALES CHART

            st.subheader("Recent Sales History")

            chart_data = daily_sales.reset_index()
            chart_data.columns = ["Date", "Quantity Sold"]

            fig = px.line(
                chart_data,
                x="Date",
                y="Quantity Sold",
                markers=True,
                title=f"Daily Sales: {selected_product}",
                color_discrete_sequence=["#2E8B57"]
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

            # EXPLANATION

            st.subheader("AI Insights")

            st.write(
                f"Based on recorded sales, your store sells "
                f"approximately {average_daily_sales:.1f} "
                f"units of {selected_product} per day."
            )

            st.write(
                f"For the next {forecast_days} days, "
                f"estimated demand is "
                f"{predicted_demand:.1f} units."
            )

            st.write(
                "The recommendation considers current stock "
                "and includes a 10% safety buffer."
            )

            st.caption(
                "This is an initial statistical baseline, "
                "not a trained machine-learning model. "
                "It assumes recent sales patterns continue."
            )
            st.write("Currently, FreshStart uses a statistical forecasting " \
            "prototype to demonstrate how the platform can predict " \
            "product demand and help stores make smarter purchasing decisions. " \
            "My goal is to develop a more advanced AI-powered system " \
            "that considers seasonality, customer behavior, historical sales, "
            "and expiration dates. At this stage, I am focused" \
            " on building the core platform and demonstrating its real-world potential." \
            " The forecasting engine is designed to be upgraded" \
            " with machine learning as the project develops.")