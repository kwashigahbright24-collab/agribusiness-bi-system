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
    return create_engine(url, pool_pre_ping=True, connect_args={"ssl":{"check_hostname": False}})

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
        farmers.columns = [c.lower() for c in farmers.columns]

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

        if not farmers.empty:
            df_gender = farmers.groupby("gender").size().reset_index(name="Total")
            fig_gender = px.pie(df_gender, values="Total", names="gender", hole=0.4,
                                title="Gender Distribution - Male vs Female",
                                color_discrete_map={"Male": "#2E86AB", "Female": "#F18F01"})
            st.plotly_chart(fig_gender, use_container_width=True)

            by_region = farmers.groupby("region", as_index=False).size()
            by_region.columns = ["region", "Farmer_Count"]
            fig1 = px.bar(by_region, x="region", y="Farmer_Count",
                          title="Farmers by Region", color="region")
            st.plotly_chart(fig1, use_container_width=True)

            top_farmers = load_data("""
                SELECT f.Farmer_Name, SUM(s.Total_Sales_GHS) AS Total_Sales
                FROM sales s
                JOIN farmers f ON s.Farmer_ID = f.Farmer_ID
                GROUP BY f.Farmer_Name
                ORDER BY Total_Sales DESC
                LIMIT 10
            """)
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

        if not products.empty:
            products["Profit_Per_Unit_GHS"] = (
                products["Unit_Selling_Price_GHS"] - products["Unit_Cost_GHS"]
            ).round(2)
            products["Profit_Margin_Percent"] = (
                products["Profit_Per_Unit_GHS"] / products["Unit_Selling_Price_GHS"] * 100
            ).round(2)

            st.dataframe(products, use_container_width=True, hide_index=True)

            st.subheader("Product Category Analysis")
            category_summary = products.groupby("Category", as_index=False).agg(
                Product_Count=("Product_ID", "count"),
                Average_Selling_Price_GHS=("Unit_Selling_Price_GHS", "mean"),
                Average_Cost_GHS=("Unit_Cost_GHS", "mean"),
                Average_Profit_Per_Unit_GHS=("Profit_Per_Unit_GHS", "mean"),
                Average_Profit_Margin_Percent=("Profit_Margin_Percent", "mean"),
            ).round(2).sort_values("Product_Count", ascending=False)

            st.dataframe(category_summary, use_container_width=True, hide_index=True)

            fig_cat = px.bar(
                category_summary, x="Category", y="Product_Count",
                title="Number of Products by Category",
                color="Category", text="Product_Count"
            )
            fig_cat.update_traces(textposition="outside")
            st.plotly_chart(fig_cat, use_container_width=True)

            products_sorted = products.sort_values(
                "Unit_Selling_Price_GHS", ascending=False
            )
            fig = px.bar(
                products_sorted, x="Product_Name", y="Unit_Selling_Price_GHS",
                color="Category", title="Selling price by product (GHS)",
                text="Unit_Selling_Price_GHS",
                labels={"Unit_Selling_Price_GHS": "Selling Price (GHS)"}
            )
            fig.update_traces(textposition="outside")
            fig.update_xaxes(categoryorder="total descending")
            st.plotly_chart(fig, use_container_width=True)
            st.caption("Note: Units differ. Onions per bag, Tomatoes per crate, "
                       "Plantain per bunch, Yam per tuber, others per kg.")

            profit_sorted = products.sort_values(
                "Profit_Per_Unit_GHS", ascending=False
            )
            fig_profit = px.bar(
                profit_sorted, x="Product_Name", y="Profit_Per_Unit_GHS",
                color="Category", title="Profit per unit by product (GHS)",
                text="Profit_Per_Unit_GHS",
                labels={"Profit_Per_Unit_GHS": "Profit per Unit (GHS)"}
            )
            fig_profit.update_traces(textposition="outside")
            fig_profit.update_xaxes(categoryorder="total descending")
            st.plotly_chart(fig_profit, use_container_width=True)
            st.caption("Profit per Unit = Unit Selling Price - Unit Cost. "
                       "Units differ as noted above.")
        else:
            st.info("No product records available.")

    elif page == "Sales Analytics":
        st.subheader("Sales Analysis")
        sales = load_data("""
            SELECT s.Sale_ID, s.Sale_Date, f.Farmer_Name, p.Product_Name,
                   p.Category, s.Quantity_Sold, s.Unit_Selling_Price_GHS,
                   s.Total_Sales_GHS, s.Total_Cost_GHS, s.Profit_GHS,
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

            if filtered.empty:
                st.warning("No sales found in the selected date range.")
            else:
                total_revenue = filtered["Total_Sales_GHS"].sum()
                total_profit = filtered["Profit_GHS"].sum()
                margin = (total_profit / total_revenue * 100) if total_revenue else 0

                a, b, c = st.columns(3)
                a.metric("Revenue in selected period", f"GHS {total_revenue:,.2f}")
                b.metric("Profit in selected period", f"GHS {total_profit:,.2f}")
                c.metric("Profit Margin", f"{margin:.2f}%")

                d, e, f = st.columns(3)
                d.metric("Total Transactions", f"{len(filtered):,}")
                e.metric("Units Sold", f"{filtered['Quantity_Sold'].sum():,}")
                f.metric("Average Sale Value", f"GHS {filtered['Total_Sales_GHS'].mean():,.2f}")

                st.subheader("Monthly Revenue and Profit Trend")
                monthly = filtered.copy()
                monthly["Month"] = monthly["Sale_Date"].dt.to_period("M").astype(str)
                monthly = monthly.groupby("Month", as_index=False).agg(
                    Revenue=("Total_Sales_GHS", "sum"),
                    Profit=("Profit_GHS", "sum")
                ).round(2)
                fig_month = px.line(monthly, x="Month", y=["Revenue", "Profit"],
                                    markers=True, title="Monthly Revenue and Profit (GHS)")
                st.plotly_chart(fig_month, use_container_width=True)

                st.subheader("Revenue and Profit by Product")
                by_product = filtered.groupby(
                    ["Product_Name", "Category"], as_index=False
                ).agg(
                    Transactions=("Sale_ID", "count"),
                    Quantity_Sold=("Quantity_Sold", "sum"),
                    Revenue_GHS=("Total_Sales_GHS", "sum"),
                    Profit_GHS=("Profit_GHS", "sum")
                ).round(2)
                by_product["Profit_Margin_Percent"] = (
                    by_product["Profit_GHS"] / by_product["Revenue_GHS"] * 100
                ).round(2)
                by_product = by_product.sort_values("Revenue_GHS", ascending=False)

                st.dataframe(by_product, use_container_width=True, hide_index=True)

                fig = px.bar(by_product, x="Product_Name", y="Revenue_GHS",
                             color="Category", text="Revenue_GHS",
                             title="Revenue by product (GHS)")
                fig.update_traces(textposition="outside", texttemplate="%{text:,.0f}")
                fig.update_xaxes(categoryorder="total descending")
                st.plotly_chart(fig, use_container_width=True)
                st.caption("Note: Units differ. Onions per bag, Tomatoes per crate, "
                           "Plantain per bunch, Yam per tuber, others per kg. "
                           "This explains why Onions and Tomatoes dominate revenue.")

                fig_profit = px.bar(by_product, x="Product_Name", y="Profit_GHS",
                                    color="Category", text="Profit_GHS",
                                    title="Profit by product (GHS)")
                fig_profit.update_traces(textposition="outside", texttemplate="%{text:,.0f}")
                fig_profit.update_xaxes(categoryorder="total descending")
                st.plotly_chart(fig_profit, use_container_width=True)

                st.subheader("Payment Method Analysis")
                by_payment = filtered.groupby("Payment_Method", as_index=False).agg(
                    Transactions=("Sale_ID", "count"),
                    Revenue_GHS=("Total_Sales_GHS", "sum"),
                    Profit_GHS=("Profit_GHS", "sum")
                ).round(2).sort_values("Transactions", ascending=False)
                by_payment["Transaction_Share_Percent"] = (
                    by_payment["Transactions"] / len(filtered) * 100
                ).round(2)

                st.dataframe(by_payment, use_container_width=True, hide_index=True)

                col1, col2 = st.columns(2)
                with col1:
                    fig_pay = px.pie(by_payment, names="Payment_Method",
                                     values="Transactions", hole=0.4,
                                     title="Transactions by Payment Method")
                    fig_pay.update_traces(textinfo="percent+label")
                    st.plotly_chart(fig_pay, use_container_width=True)
                with col2:
                    fig_pay_rev = px.bar(by_payment, x="Payment_Method", y="Revenue_GHS",
                                         color="Payment_Method", text="Revenue_GHS",
                                         title="Revenue by Payment Method (GHS)")
                    fig_pay_rev.update_traces(textposition="outside",
                                              texttemplate="%{text:,.0f}")
                    st.plotly_chart(fig_pay_rev, use_container_width=True)

                st.subheader("Top 10 Farmers by Revenue")
                top_farmers = filtered.groupby("Farmer_Name", as_index=False).agg(
                    Transactions=("Sale_ID", "count"),
                    Quantity_Sold=("Quantity_Sold", "sum"),
                    Revenue_GHS=("Total_Sales_GHS", "sum"),
                    Profit_GHS=("Profit_GHS", "sum")
                ).round(2).sort_values("Revenue_GHS", ascending=False).head(10)

                st.dataframe(top_farmers, use_container_width=True, hide_index=True)
                fig_top = px.bar(top_farmers, x="Farmer_Name", y="Revenue_GHS",
                                 text="Revenue_GHS",
                                 title="Top 10 Farmers by Revenue (GHS)")
                fig_top.update_traces(textposition="outside", texttemplate="%{text:,.0f}")
                fig_top.update_xaxes(categoryorder="total descending")
                st.plotly_chart(fig_top, use_container_width=True)

                st.subheader("Sales Records")
                st.dataframe(filtered, use_container_width=True, hide_index=True)
                st.download_button("Download sales report",
                                   filtered.to_csv(index=False).encode("utf-8"),
                                   "sales_report.csv", "text/csv")
        else:
            st.info("No sales records are available yet.")

    elif page == "Inventory":
        st.subheader("Inventory Monitoring")
        inventory = load_data("""
            SELECT p.Product_ID, p.Product_Name, p.Category,
                   p.Unit_Cost_GHS, p.Unit_Selling_Price_GHS,
                   i.Opening_Stock_Units, i.Stock_Received_Units,
                   i.Quantity_Sold_Units, i.Closing_Stock_Units,
                   i.Stock_As_Of_Date
            FROM inventory i
            JOIN products p ON i.Product_ID = p.Product_ID
            ORDER BY p.Product_Name
        """)
        if not inventory.empty:
            inventory["Calculated_Closing_Stock"] = (
                inventory["Opening_Stock_Units"]
                + inventory["Stock_Received_Units"]
                - inventory["Quantity_Sold_Units"]
            )
            inventory["Available_Stock_Units"] = (
                inventory["Opening_Stock_Units"] + inventory["Stock_Received_Units"]
            )
            inventory["Sell_Through_Percent"] = (
                inventory["Quantity_Sold_Units"] / inventory["Available_Stock_Units"] * 100
            ).round(2)
            inventory["Closing_Stock_Value_At_Cost_GHS"] = (
                inventory["Calculated_Closing_Stock"] * inventory["Unit_Cost_GHS"]
            ).round(2)
            inventory["Closing_Stock_Value_At_Selling_Price_GHS"] = (
                inventory["Calculated_Closing_Stock"] * inventory["Unit_Selling_Price_GHS"]
            ).round(2)

            def stock_status(units):
                if units < 0:
                    return "Shortage"
                elif units < 500:
                    return "Low Stock - Reorder"
                elif units < 1000:
                    return "Moderate"
                else:
                    return "Healthy"

            inventory["Stock_Status"] = inventory["Calculated_Closing_Stock"].apply(stock_status)

            total_available = inventory["Available_Stock_Units"].sum()
            total_sold = inventory["Quantity_Sold_Units"].sum()
            total_closing = inventory["Calculated_Closing_Stock"].sum()
            overall_sell_through = (total_sold / total_available * 100) if total_available else 0

            a, b, c = st.columns(3)
            a.metric("Total Opening Stock", f"{inventory['Opening_Stock_Units'].sum():,} units")
            b.metric("Total Stock Received", f"{inventory['Stock_Received_Units'].sum():,} units")
            c.metric("Total Available Stock", f"{total_available:,} units")

            d, e, f = st.columns(3)
            d.metric("Total Quantity Sold", f"{total_sold:,} units")
            e.metric("Total Closing Stock", f"{total_closing:,} units")
            f.metric("Overall Sell-Through Rate", f"{overall_sell_through:.2f}%")

            g, h = st.columns(2)
            g.metric("Closing Stock Value at Cost",
                     f"GHS {inventory['Closing_Stock_Value_At_Cost_GHS'].sum():,.2f}")
            h.metric("Closing Stock Value at Selling Price",
                     f"GHS {inventory['Closing_Stock_Value_At_Selling_Price_GHS'].sum():,.2f}")

            st.caption(f"Stock as of: {inventory['Stock_As_Of_Date'].max()}")

            shortage = inventory[inventory["Calculated_Closing_Stock"] < 0]
            if not shortage.empty:
                st.warning(f"⚠️ Stock shortage! {len(shortage)} products sold more than available: {', '.join(shortage['Product_Name'].tolist())}")

            low_stock = inventory[inventory["Stock_Status"] == "Low Stock - Reorder"]
            if not low_stock.empty:
                st.warning(f"🔔 Low stock alert! {len(low_stock)} products below 500 units, reorder soon: {', '.join(low_stock['Product_Name'].tolist())}")
            else:
                st.success("✅ No product is below the 500-unit reorder level.")

            st.subheader("Inventory Details (Lowest Closing Stock First)")
            inventory_sorted = inventory.sort_values("Calculated_Closing_Stock")
            st.dataframe(inventory_sorted, use_container_width=True, hide_index=True)

            fig = px.bar(inventory, x="Product_Name", y="Calculated_Closing_Stock",
                         color="Category", text="Calculated_Closing_Stock",
                         title="Closing stock by product (Calculated: Opening + Received - Sold)",
                         labels={"Calculated_Closing_Stock": "Closing Stock (units)"})
            fig.update_traces(textposition="outside")
            fig.update_xaxes(categoryorder="total descending")
            fig.add_hline(y=500, line_dash="dash", line_color="red",
                          annotation_text="Reorder level: 500 units")
            st.plotly_chart(fig, use_container_width=True)
            st.caption("Note: Units differ. Onions per bag, Tomatoes per crate, "
                       "Plantain per bunch, Yam per tuber, others per kg.")

            st.subheader("Sell-Through Rate by Product")
            fig_sell = px.bar(inventory, x="Product_Name", y="Sell_Through_Percent",
                              color="Category", text="Sell_Through_Percent",
                              title="Sell-Through Rate by Product (%)",
                              labels={"Sell_Through_Percent": "Sell-Through (%)"})
            fig_sell.update_traces(textposition="outside", texttemplate="%{text:.2f}%")
            fig_sell.update_xaxes(categoryorder="total descending")
            fig_sell.update_yaxes(range=[0, 105])
            st.plotly_chart(fig_sell, use_container_width=True)
            st.caption("Sell-Through % = Quantity Sold / (Opening Stock + Stock Received) x 100")

            st.subheader("Stock Status Summary")
            status_summary = inventory.groupby("Stock_Status", as_index=False).agg(
                Product_Count=("Product_ID", "count"),
                Closing_Stock_Units=("Calculated_Closing_Stock", "sum")
            ).sort_values("Product_Count", ascending=False)
            st.dataframe(status_summary, use_container_width=True, hide_index=True)

            fig_status = px.pie(status_summary, names="Stock_Status",
                                values="Product_Count", hole=0.4,
                                title="Products by Stock Status")
            fig_status.update_traces(textinfo="percent+label")
            st.plotly_chart(fig_status, use_container_width=True)

            st.download_button("Download inventory report",
                               inventory_sorted.to_csv(index=False).encode("utf-8"),
                               "inventory_report.csv", "text/csv")
        else:
            st.info("No inventory records available.")

    elif page == "Expenses":
        st.subheader("Operating Expenses")
        expenses = load_data("""
            SELECT e.Expense_ID, e.Farmer_ID, f.Farmer_Name, e.Expense_Date,
                   e.Expense_Category, e.Description, e.Amount_GHS,
                   e.Payment_Method
            FROM expenses e
            LEFT JOIN farmers f ON e.Farmer_ID = f.Farmer_ID
            ORDER BY e.Expense_Date DESC
        """)
        if not expenses.empty:
            expenses["Expense_Date"] = pd.to_datetime(expenses["Expense_Date"])
            start_date = st.date_input("Start date", value=expenses["Expense_Date"].min().date(),
                                       key="expenses_start")
            end_date = st.date_input("End date", value=expenses["Expense_Date"].max().date(),
                                     key="expenses_end")
            filtered = expenses[
                (expenses["Expense_Date"].dt.date >= start_date) &
                (expenses["Expense_Date"].dt.date <= end_date)
            ]

            if filtered.empty:
                st.warning("No expenses found in the selected date range.")
            else:
                total_expenses = filtered["Amount_GHS"].sum()

                a, b, c = st.columns(3)
                a.metric("Total Expenses", f"GHS {total_expenses:,.2f}")
                b.metric("Total Expense Records", f"{len(filtered):,}")
                c.metric("Average Expense", f"GHS {filtered['Amount_GHS'].mean():,.2f}")

                d, e, f = st.columns(3)
                d.metric("Smallest Expense", f"GHS {filtered['Amount_GHS'].min():,.2f}")
                e.metric("Largest Expense", f"GHS {filtered['Amount_GHS'].max():,.2f}")
                f.metric("Expense Categories", f"{filtered['Expense_Category'].nunique():,}")

                sales_profit = load_data("""
                    SELECT COALESCE(SUM(Total_Sales_GHS),0) AS Revenue,
                           COALESCE(SUM(Profit_GHS),0) AS Profit
                    FROM sales
                    WHERE Sale_Date BETWEEN :start_date AND :end_date
                """, params={"start_date": start_date, "end_date": end_date}).iloc[0]

                revenue = sales_profit["Revenue"]
                gross_profit = sales_profit["Profit"]
                net_profit = gross_profit - total_expenses
                expense_ratio = (total_expenses / revenue * 100) if revenue else 0

                st.subheader("Profit After Expenses")
                g, h, i = st.columns(3)
                g.metric("Revenue (same period)", f"GHS {revenue:,.2f}")
                h.metric("Sales Profit (same period)", f"GHS {gross_profit:,.2f}")
                i.metric("Net Profit After Expenses", f"GHS {net_profit:,.2f}")
                st.caption(f"Expenses are {expense_ratio:.2f}% of revenue in the selected period. "
                           "Net Profit = Sales Profit - Total Expenses.")

                st.subheader("Monthly Expenses Trend")
                monthly = filtered.copy()
                monthly["Month"] = monthly["Expense_Date"].dt.to_period("M").astype(str)
                monthly = monthly.groupby("Month", as_index=False).agg(
                    Expenses_GHS=("Amount_GHS", "sum"),
                    Records=("Expense_ID", "count")
                ).round(2)
                fig_month = px.line(monthly, x="Month", y="Expenses_GHS", markers=True,
                                    title="Monthly Expenses (GHS)")
                st.plotly_chart(fig_month, use_container_width=True)

                st.subheader("Expenses by Category")
                by_category = filtered.groupby("Expense_Category", as_index=False).agg(
                    Records=("Expense_ID", "count"),
                    Total_GHS=("Amount_GHS", "sum"),
                    Average_GHS=("Amount_GHS", "mean")
                ).round(2).sort_values("Total_GHS", ascending=False)
                by_category["Share_Percent"] = (
                    by_category["Total_GHS"] / total_expenses * 100
                ).round(2)

                st.dataframe(by_category, use_container_width=True, hide_index=True)

                col1, col2 = st.columns(2)
                with col1:
                    fig = px.pie(by_category, names="Expense_Category", values="Total_GHS",
                                 hole=0.4, title="Expenses by category")
                    fig.update_traces(textinfo="percent+label")
                    st.plotly_chart(fig, use_container_width=True)
                with col2:
                    fig_cat = px.bar(by_category, x="Expense_Category", y="Total_GHS",
                                     color="Expense_Category", text="Total_GHS",
                                     title="Total Expenses by Category (GHS)")
                    fig_cat.update_traces(textposition="outside",
                                          texttemplate="%{text:,.0f}")
                    fig_cat.update_xaxes(categoryorder="total descending")
                    st.plotly_chart(fig_cat, use_container_width=True)

                st.subheader("Payment Method Analysis")
                by_payment = filtered.groupby("Payment_Method", as_index=False).agg(
                    Records=("Expense_ID", "count"),
                    Total_GHS=("Amount_GHS", "sum"),
                    Average_GHS=("Amount_GHS", "mean")
                ).round(2).sort_values("Records", ascending=False)
                by_payment["Record_Share_Percent"] = (
                    by_payment["Records"] / len(filtered) * 100
                ).round(2)

                st.dataframe(by_payment, use_container_width=True, hide_index=True)

                col3, col4 = st.columns(2)
                with col3:
                    fig_pay = px.pie(by_payment, names="Payment_Method", values="Records",
                                     hole=0.4, title="Expense Records by Payment Method")
                    fig_pay.update_traces(textinfo="percent+label")
                    st.plotly_chart(fig_pay, use_container_width=True)
                with col4:
                    fig_pay_amt = px.bar(by_payment, x="Payment_Method", y="Total_GHS",
                                         color="Payment_Method", text="Total_GHS",
                                         title="Expense Amount by Payment Method (GHS)")
                    fig_pay_amt.update_traces(textposition="outside",
                                              texttemplate="%{text:,.0f}")
                    st.plotly_chart(fig_pay_amt, use_container_width=True)

                st.subheader("Expense Records")
                st.dataframe(filtered, use_container_width=True, hide_index=True)
                st.download_button("Download expense report",
                                   filtered.to_csv(index=False).encode("utf-8"),
                                   "expenses_report.csv", "text/csv")
        else:
            st.info("No expense records available.")

    elif page == "Farm Size & Geographics":  # <-- ADDED 3: New page
        geographics.show_geographics(load_data)

except Exception as error:
    st.error("The application could not connect to the database or load its tables.")
    st.write("Check that MySQL Server is running, schema.sql has been executed, "
             "the CSV files have been imported, and your .env settings are correct.")
    st.code(str(error))