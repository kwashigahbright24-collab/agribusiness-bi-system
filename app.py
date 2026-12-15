import os
import pandas as pd
import streamlit as st
import plotly.express as px
from dotenv import load_dotenv
from sqlalchemy import create_engine, URL, text
import geographics  # <-- ADDED 1: To connect geographics.py

load_dotenv()

st.set_page_config(
    page_title="Agribusiness BI & Sales Analytics",
    page_icon="🌾",
    layout="wide"
)

@st.cache_resource
def get_engine():
    url = URL.create(
        "mysql+pymysql",
        username=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", ""),
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "3306")),
        database=os.getenv("DB_NAME", "agribusiness_bi"),
    )
    return create_engine(url, pool_pre_ping=True)

def load_data(query, params=None):
    return pd.read_sql(text(query), get_engine(), params=params or {})

st.sidebar.title("🌾 Agribusiness System")
page = st.sidebar.radio(
    "Navigation",
    ["Dashboard", "Farmers", "Products", "Sales Analytics", "Inventory", "Expenses", "Farm Size & Geographics"]  # <-- ADDED 2: New page
)

st.title("🌾 Agribusiness Business Intelligence and Sales Analytics System")
st.caption("Monitor farmers, products, sales, stock and operating expenses.")

try:
    # Test the database connection before displaying any page.
    with get_engine().connect() as connection:
        connection.execute(text("SELECT 1"))

    if page == "Dashboard":
        farmer_count = load_data("SELECT COUNT(*) AS total FROM farmers").iloc[0, 0]
        product_count = load_data("SELECT COUNT(*) AS total FROM products").iloc[0, 0]
        sales_summary = load_data("""
            SELECT COALESCE(SUM(Total_Sales_GHS),0) AS revenue,
                   COALESCE(SUM(Profit_GHS),0) AS profit,
                   COALESCE(SUM(Quantity_Sold),0) AS units
            FROM sales
        """).iloc[0]
        expense_total = load_data(
            "SELECT COALESCE(SUM(Amount_GHS),0) AS total FROM expenses"
        ).iloc[0, 0]
        # FIX: Use same calculated closing stock as Inventory page
        stock_total = load_data(
            "SELECT COALESCE(SUM(Opening_Stock_Units + Stock_Received_Units - Quantity_Sold_Units),0) AS total FROM inventory"
        ).iloc[0, 0]

        c1, c2, c3 = st.columns(3)
        c1.metric("Total Farmers", f"{farmer_count:,}")
        c2.metric("Products", f"{product_count:,}")
        c3.metric("Units Sold", f"{int(sales_summary['units']):,}")

        c4, c5, c6 = st.columns(3)
        c4.metric("Total Revenue", f"GHS {sales_summary['revenue']:,.2f}")
        c5.metric("Sales Profit", f"GHS {sales_summary['profit']:,.2f}")
        c6.metric("Total Expenses", f"GHS {expense_total:,.2f}")

        st.subheader("Sales over time")
        monthly = load_data("""
            SELECT DATE_FORMAT(Sale_Date, '%Y-%m') AS Month,
                   SUM(Total_Sales_GHS) AS Revenue,
                   SUM(Profit_GHS) AS Profit
            FROM sales
            GROUP BY DATE_FORMAT(Sale_Date, '%Y-%m')
            ORDER BY Month
        """)
        if not monthly.empty:
            fig = px.line(monthly, x="Month", y=["Revenue", "Profit"],
                          markers=True, title="Monthly revenue and profit (GHS)")
            st.plotly_chart(fig, use_container_width=True)
        st.caption(f"Closing stock across products: {stock_total:,} units")

    elif page == "Farmers":
        st.subheader("Farmer Records")
        farmers = load_data("SELECT * FROM farmers")
        # FIX: Normalize column names so 'region'/'gender' works
        # whether DB returns 'Region' or 'region'
        farmers.columns = [c.lower() for c in farmers.columns]

        # --- NEW: Multi-Select Region + Gender Filter ---
        all_regions = sorted(farmers["region"].dropna().unique().tolist())
        selected_regions = st.multiselect(
            "Select Region(s) - Compare 1, 2, 3, 4 or All",
            options=all_regions,
            default=all_regions
        )
        selected_gender = st.multiselect(
            "Select Gender",
            options=["Male", "Female"],
            default=["Male", "Female"]
        )

        farmers = farmers[
            (farmers["region"].isin(selected_regions)) &
            (farmers["gender"].isin(selected_gender))
        ]
        st.metric("Farmers displayed", len(farmers))

        # --- NEW GRAPHS ---
        if not farmers.empty:
            # Gender Chart - Male vs Female
            df_gender = farmers.groupby("gender").size().reset_index(name="Total")
            fig_gender = px.pie(df_gender, values="Total", names="gender", hole=0.4,
                                title="Gender Distribution - Male vs Female",
                                color_discrete_map={"Male": "#2E86AB", "Female": "#F18F01"})
            st.plotly_chart(fig_gender, use_container_width=True)

            # Graph 1: Farmers by Region
            by_region = farmers.groupby("region", as_index=False).size()
            by_region.columns = ["region", "Farmer_Count"]
            fig1 = px.bar(by_region, x="region", y="Farmer_Count",
                          title="Farmers by Region", color="region")
            st.plotly_chart(fig1, use_container_width=True)

            # Graph 2: Top Farmers by Sales
            top_farmers = load_data("""
                SELECT f.Farmer_Name, SUM(s.Total_Sales_GHS) AS Total_Sales
                FROM sales s
                JOIN farmers f ON s.Farmer_ID = f.Farmer_ID
                GROUP BY f.Farmer_Name
                ORDER BY Total_Sales DESC
                LIMIT 10
            """)
            # FIX: Only show top farmers who are in the filtered Region/Gender
            if not top_farmers.empty:
                filtered_names = farmers["farmer_name"].tolist()
                top_farmers = top_farmers[top_farmers["Farmer_Name"].isin(filtered_names)]
                if not top_farmers.empty:
                    fig2 = px.bar(top_farmers, x="Farmer_Name", y="Total_Sales",
                                  title="Top 10 Farmers by Total Sales (GHS)")
                    st.plotly_chart(fig2, use_container_width=True)

        st.dataframe(farmers, use_container_width=True, hide_index=True)
        st.download_button("Download farmer records",
                           farmers.to_csv(index=False).encode("utf-8"),
                           "farmers_report.csv", "text/csv")

    elif page == "Products":
        st.subheader("Product Catalogue")
        products = load_data("SELECT * FROM products ORDER BY Product_Name")
        st.dataframe(products, use_container_width=True, hide_index=True)
        if not products.empty:
            fig = px.bar(products, x="Product_Name", y="Unit_Selling_Price_GHS",
                         color="Category", title="Selling price by product (GHS)")
            st.plotly_chart(fig, use_container_width=True)

    elif page == "Sales Analytics":
        st.subheader("Sales Analysis")
        sales = load_data("""
            SELECT s.Sale_ID, s.Sale_Date, f.Farmer_Name, p.Product_Name,
                   s.Quantity_Sold, s.Total_Sales_GHS, s.Profit_GHS,
                   s.Payment_Method
            FROM sales s
            JOIN farmers f ON s.Farmer_ID = f.Farmer_ID
            JOIN products p ON s.Product_ID = p.Product_ID
            ORDER BY s.Sale_Date DESC
        """)
        if not sales.empty:
            sales["Sale_Date"] = pd.to_datetime(sales["Sale_Date"])
            start_date = st.date_input("Start date", value=sales["Sale_Date"].min().date())
            end_date = st.date_input("End date", value=sales["Sale_Date"].max().date())
            filtered = sales[
                (sales["Sale_Date"].dt.date >= start_date) &
                (sales["Sale_Date"].dt.date <= end_date)
            ]
            a, b = st.columns(2)
            a.metric("Revenue in selected period",
                     f"GHS {filtered['Total_Sales_GHS'].sum():,.2f}")
            b.metric("Profit in selected period",
                     f"GHS {filtered['Profit_GHS'].sum():,.2f}")
            by_product = filtered.groupby("Product_Name", as_index=False)[
                "Total_Sales_GHS"
            ].sum().sort_values("Total_Sales_GHS", ascending=False)
            if not by_product.empty:
                fig = px.bar(by_product, x="Product_Name", y="Total_Sales_GHS",
                             title="Revenue by product (GHS)")
                st.plotly_chart(fig, use_container_width=True)
            st.dataframe(filtered, use_container_width=True, hide_index=True)
            st.download_button("Download sales report",
                               filtered.to_csv(index=False).encode("utf-8"),
                               "sales_report.csv", "text/csv")
        else:
            st.info("No sales records are available yet.")

    elif page == "Inventory":
        st.subheader("Inventory Monitoring")
        inventory = load_data("""
            SELECT p.Product_Name, p.Category, i.Opening_Stock_Units,
                   i.Stock_Received_Units, i.Quantity_Sold_Units,
                   i.Closing_Stock_Units, i.Stock_As_Of_Date
            FROM inventory i
            JOIN products p ON i.Product_ID = p.Product_ID
            ORDER BY p.Product_Name
        """)
        # --- FIX: Calculate Closing Stock live, don't use DB column ---
        if not inventory.empty:
            inventory["Calculated_Closing_Stock"] = (
                inventory["Opening_Stock_Units"]
                + inventory["Stock_Received_Units"]
                - inventory["Quantity_Sold_Units"]
            )
            # Show shortage warning
            shortage = inventory[inventory["Calculated_Closing_Stock"] < 0]
            if not shortage.empty:
                st.warning(f"⚠️ Stock shortage! {len(shortage)} products sold more than available: {', '.join(shortage['Product_Name'].tolist())}")

            st.dataframe(inventory, use_container_width=True, hide_index=True)

            fig = px.bar(inventory, x="Product_Name", y="Calculated_Closing_Stock",
                         color="Category", title="Closing stock by product (Calculated: Opening + Received - Sold)")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No inventory records available.")

    elif page == "Expenses":
        st.subheader("Operating Expenses")
        expenses = load_data("""
            SELECT Expense_ID, Expense_Date, Expense_Category,
                   Description, Amount_GHS, Payment_Method
            FROM expenses
            ORDER BY Expense_Date DESC
        """)
        total = expenses["Amount_GHS"].sum() if not expenses.empty else 0
        st.metric("Total recorded expenses", f"GHS {total:,.2f}")
        st.dataframe(expenses, use_container_width=True, hide_index=True)
        if not expenses.empty:
            by_category = expenses.groupby("Expense_Category", as_index=False)[
                "Amount_GHS"
            ].sum().sort_values("Amount_GHS", ascending=False)
            fig = px.pie(by_category, names="Expense_Category", values="Amount_GHS",
                         title="Expenses by category")
            st.plotly_chart(fig, use_container_width=True)
            st.download_button("Download expense report",
                               expenses.to_csv(index=False).encode("utf-8"),
                               "expenses_report.csv", "text/csv")

    elif page == "Farm Size & Geographics":  # <-- ADDED 3: New page
        geographics.show_geographics(load_data)

except Exception as error:
    st.error("The application could not connect to the database or load its tables.")
    st.write("Check that MySQL Server is running, schema.sql has been executed, "
             "the CSV files have been imported, and your .env settings are correct.")
    st.code(str(error))