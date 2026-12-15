AGRIBUSINESS BI AND SALES ANALYTICS SYSTEM — DATASET GUIDE

Files supplied:
1. farmers_1000_records.csv — original farmer dataset (1,000 records).
2. products.csv — product catalogue (12 products).
3. sales.csv — 3,000 sales transactions.
4. inventory.csv — stock summary for each product (12 records).
5. expenses.csv — 600 operational expense records.

Relationships:
- farmers.Farmer_ID links to sales.Farmer_ID and expenses.Farmer_ID.
- products.Product_ID links to sales.Product_ID and inventory.Product_ID.

Important:
- Monetary values are in Ghana cedis (GHS).
- Sales, expenses and inventory are synthetic/sample data created for your academic project.
- Dates cover 2025 through 2026.
- Profit_GHS in sales.csv is calculated as Total_Sales_GHS minus Total_Cost_GHS.
- Inventory is a sample snapshot as of 2026-12-01. It is not a live stock ledger.
- These datasets are for learning, demonstration and project development, not real business reporting.
