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
st.write("Track your food waste and prevent it with FreshStart!")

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
        data = data.drop_duplicates()
        data = data.drop(columns=["Expired"], errors="ignore")

        return data

    return pd.DataFrame(columns=COLUMNS)



def save_data(data):
    # Save only official inventory columns
    clean_data = data.reindex(columns=COLUMNS)
    clean_data.to_csv(FILE_PATH, index=False)



if "products" not in st.session_state:
    st.session_state.products = load_data()


df = st.session_state.products.copy()


# EXPIRATION STATUS

df["Expiration Date"] = pd.to_datetime(
    df["Expiration Date"],
    errors="coerce"
)

today = pd.Timestamp.today().normalize()

df["Days Until Expiration"] = (
    df["Expiration Date"] - today
).dt.days

def get_expiration_status(days):
    if pd.isna(days):
        return "Unknown"
    elif days < 0:
        return "Expired"
    elif days <= 3:
        return "Expiring Soon"
    else:
        return "Fresh"

df["Status"] = df["Days Until Expiration"].apply(
    get_expiration_status
)


# SMART DISCOUNT RECOMMENDATIONS

def get_recommended_discount(days):
    if pd.isna(days):
        return 0
    elif days < 0:
        return 0
    elif days <= 1:
        return 30
    elif days <= 2:
        return 20
    elif days <= 3:
        return 10
    else:
        return 0

df["Recommended Discount"] = (
    df["Days Until Expiration"].apply(
        get_recommended_discount
    )
)

df["Suggested Price"] = (
    pd.to_numeric(df["Selling Price"], errors="coerce").fillna(0)
    * (1 - df["Recommended Discount"] / 100)
).round(2)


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
"Predictions"
]
)

# 5. DASHBOARD

if page == "Dashboard":

    st.divider()

    if total_purchased > 0:
        waste_rate = (total_wasted / total_purchased) * 100
    else:
        waste_rate = 0

    
# EXPIRATION ALERTS

    st.subheader("⚠️ Expiration Alerts")

    expired_products = df[
        df["Status"] == "Expired"
    ]

    expiring_products = df[
        df["Status"] == "Expiring Soon"
    ]

    fresh_products = df[
        df["Status"] == "Fresh"
    ]

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Expired Products",
        len(expired_products),
        delta="Needs attention",
        delta_color="inverse"
    )

    col2.metric(
        "Expiring Soon",
        len(expiring_products),
        delta="Next 3 days",
        delta_color="inverse"
    )

    col3.metric(
        "Fresh Products",
        len(fresh_products)
    )

    if not expired_products.empty:
        st.error("🚨 Some products have already expired!")

        st.dataframe(
            expired_products[
                ["Product", "Expiration Date", "Days Until Expiration"]
            ],
            use_container_width=True,
            hide_index=True
        )

    if not expiring_products.empty:
        st.warning("⚠️ These products are expiring soon!")

        st.dataframe(
            expiring_products[
                ["Product", "Expiration Date", "Days Until Expiration"]
            ],
            use_container_width=True,
            hide_index=True
        )

    if expired_products.empty and expiring_products.empty:
        st.success("✅ All products are fresh!")
    
        st.divider()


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

    
# SMART DISCOUNT CENTER

    st.subheader("Smart Discount Recommendations")

    discount_products = df[
        (df["Recommended Discount"] > 0)
        & (df["Status"] == "Expiring Soon")
    ].copy()

    if not discount_products.empty:

        st.info(
            "FreshStart found products that may need "
            "discounts to prevent food waste."
        )

        st.dataframe(
            discount_products[
                [
                    "Product",
                    "Expiration Date",
                    "Selling Price",
                    "Recommended Discount",
                    "Suggested Price"
                ]
            ],
            use_container_width=True,
            hide_index=True
        )

    else:

        st.success(
            "No discounts needed right now! "
            "Your products have sufficient shelf life."
        )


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
                [
                    st.session_state.products,
                    pd.DataFrame([new_product])
                ],
                ignore_index=True
            )

            st.session_state.products = updated_products
            save_data(updated_products)

            st.success(f"{product} added successfully!")
            st.rerun()

    st.divider()

    # CURRENT INVENTORY

    st.subheader("Current Inventory")

    inventory = st.session_state.products.copy()

    if inventory.empty:

        st.info("Your inventory is empty.")

    else:

        st.dataframe(
            inventory,
            use_container_width=True,
            hide_index=True
        )

        st.divider()

        st.subheader("Edit Product")

        selected_index = st.selectbox(
            "Select a product batch to edit",
            options=list(inventory.index),
            format_func=lambda i: (
                f"{inventory.loc[i, 'Product']} | "
                f"Quantity: {inventory.loc[i, 'Purchased']} | "
                f"Expires: {inventory.loc[i, 'Expiration Date']} "
                f"| Batch #{i + 1}"
            )
        )

        selected_row = inventory.loc[selected_index]

        with st.form("edit_product_form"):

            col1, col2 = st.columns(2)

            with col1:

                edit_name = st.text_input(
                    "Product Name",
                    value=str(selected_row["Product"])
                )

                edit_category = st.selectbox(
                    "Category",
                    ["Fruits", "Vegetables", "Dairy",
                     "Meat", "Bakery", "Other"],
                    index=(
                        ["Fruits", "Vegetables", "Dairy",
                         "Meat", "Bakery", "Other"].index(
                            selected_row["Category"]
                        )
                        if selected_row["Category"] in
                        ["Fruits", "Vegetables", "Dairy",
                         "Meat", "Bakery", "Other"]
                        else 5
                    )
                )

                edit_purchased = st.number_input(
                    "Quantity Purchased",
                    min_value=1,
                    value=int(selected_row["Purchased"]),
                    step=1
                )

                edit_purchase_date = st.date_input(
                    "Purchase Date",
                    value=pd.to_datetime(
                        selected_row["Purchase Date"]
                    ).date()
                )

                edit_expiration_date = st.date_input(
                    "Expiration Date",
                    value=pd.to_datetime(
                        selected_row["Expiration Date"]
                    ).date()
                )

            with col2:

                edit_purchase_price = st.number_input(
                    "Purchase Price",
                    min_value=0.0,
                    value=float(selected_row["Purchase Price"]),
                    step=0.1
                )

                edit_selling_price = st.number_input(
                    "Selling Price",
                    min_value=0.0,
                    value=float(selected_row["Selling Price"]),
                    step=0.1
                )

            edit_submitted = st.form_submit_button(
                "Save Changes",
                use_container_width=True
            )

        if edit_submitted:

            if not edit_name.strip():
                st.error("Product name cannot be empty.")

            elif edit_expiration_date < edit_purchase_date:
                st.error("Expiration date cannot be before purchase date.")

            elif edit_purchased < int(selected_row["Sold"]) + int(selected_row["Wasted"]):
                st.error("Purchased quantity cannot be less than sold + wasted.")

            else:

                updated_products = st.session_state.products.copy()

                updated_products.at[selected_index, "Product"] = edit_name.strip()
                updated_products.at[selected_index, "Category"] = edit_category
                updated_products.at[selected_index, "Purchased"] = int(edit_purchased)
                updated_products.at[selected_index, "Purchase Date"] = str(edit_purchase_date)
                updated_products.at[selected_index, "Expiration Date"] = str(edit_expiration_date)
                updated_products.at[selected_index, "Purchase Price"] = edit_purchase_price
                updated_products.at[selected_index, "Selling Price"] = edit_selling_price

                st.session_state.products = updated_products
                save_data(updated_products)

                st.success("Product updated successfully!")
                st.rerun()

        st.divider()

        st.subheader("Delete Product")

        confirm_delete = st.checkbox(
            "I confirm that I want to delete this product batch."
        )

        if st.button(
            "Delete Selected Product",
            disabled=not confirm_delete,
            use_container_width=True
        ):

            updated_products = (
                st.session_state.products
                .drop(index=selected_index)
                .reset_index(drop=True)
            )

            st.session_state.products = updated_products
            save_data(updated_products)

            st.success("Product deleted successfully!")
            st.rerun()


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

    st.subheader("Sales History")

    if not st.session_state.sales.empty:

        st.dataframe(
            st.session_state.sales,
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info("No sales recorded yet.")

if page == "Predictions":
    st.title("Predictions")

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

            st.subheader("Insights")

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
            st.caption("Currently, FreshStart uses a statistical forecasting " \
            "prototype to demonstrate how the platform can predict " \
            "product demand and help stores make smarter purchasing decisions. " \
            "My goal is to develop a more advanced AI-powered system " \
            "that considers seasonality, customer behavior, historical sales, "
            "and expiration dates. At this stage, I am focused" \
            " on building the core platform and demonstrating its real-world potential." \
            " The forecasting engine is designed to be upgraded" \
            " with machine learning as the project develops.")