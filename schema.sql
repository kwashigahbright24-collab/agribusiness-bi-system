CREATE DATABASE IF NOT EXISTS agribusiness_bi;
USE agribusiness_bi;

CREATE TABLE IF NOT EXISTS farmers (
    Farmer_ID VARCHAR(20) PRIMARY KEY,
    Farmer_Name VARCHAR(100),
    Gender VARCHAR(20),
    Age INT,
    Education_Level VARCHAR(100),
    Region VARCHAR(100),
    District VARCHAR(100),
    Years_Experience INT,
    Access_to_Credit VARCHAR(10),
    Agricultural_Training VARCHAR(10),
    Farm_Size_Ha DECIMAL(10,2)
);

CREATE TABLE IF NOT EXISTS products (
    Product_ID VARCHAR(20) PRIMARY KEY,
    Product_Name VARCHAR(100),
    Category VARCHAR(100),
    Unit VARCHAR(30),
    Unit_Selling_Price_GHS DECIMAL(12,2),
    Unit_Cost_GHS DECIMAL(12,2)
);

CREATE TABLE IF NOT EXISTS sales (
    Sale_ID VARCHAR(20) PRIMARY KEY,
    Farmer_ID VARCHAR(20),
    Product_ID VARCHAR(20),
    Sale_Date DATE,
    Quantity_Sold INT,
    Unit_Selling_Price_GHS DECIMAL(12,2),
    Total_Sales_GHS DECIMAL(14,2),
    Unit_Cost_GHS DECIMAL(12,2),
    Total_Cost_GHS DECIMAL(14,2),
    Profit_GHS DECIMAL(14,2),
    Payment_Method VARCHAR(50),
    CONSTRAINT fk_sales_farmer FOREIGN KEY (Farmer_ID) REFERENCES farmers(Farmer_ID),
    CONSTRAINT fk_sales_product FOREIGN KEY (Product_ID) REFERENCES products(Product_ID)
);

CREATE TABLE IF NOT EXISTS inventory (
    Product_ID VARCHAR(20) PRIMARY KEY,
    Opening_Stock_Units INT,
    Stock_Received_Units INT,
    Quantity_Sold_Units INT,
    Closing_Stock_Units INT,
    Stock_As_Of_Date DATE,
    CONSTRAINT fk_inventory_product FOREIGN KEY (Product_ID) REFERENCES products(Product_ID)
);

CREATE TABLE IF NOT EXISTS expenses (
    Expense_ID VARCHAR(20) PRIMARY KEY,
    Farmer_ID VARCHAR(20),
    Expense_Date DATE,
    Expense_Category VARCHAR(100),
    Description VARCHAR(255),
    Amount_GHS DECIMAL(14,2),
    Payment_Method VARCHAR(50),
    CONSTRAINT fk_expenses_farmer FOREIGN KEY (Farmer_ID) REFERENCES farmers(Farmer_ID)
);