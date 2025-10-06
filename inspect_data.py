import pandas as pd

# Load and inspect your data
print("=== TESTING NEW SCENARIO B ===")

# Load data
sales_df = pd.read_csv("AI and Data Hiring - Sales - bquxjob_64ccd08e_199878ea096.csv")
stock_df = pd.read_csv("AI and Data Hiring - Stock - stock.csv")

print("\n=== NEW SCENARIO ANALYSIS ===")
print("Scenario A: Mumbai + SKU2 (should be HIGH stock)")
mumbai_sku2 = stock_df[(stock_df['product_id'] == 'SKU2') & (stock_df['city_name'].str.lower() == 'mumbai')]
print(f"Mumbai SKU2 stock: {mumbai_sku2[['product_id', 'city_name', 'stock']].to_string()}")
mumbai_sku2_sales = sales_df[(sales_df['product_id'] == 'SKU2') & (sales_df['city_name'].str.lower() == 'mumbai')]
if len(mumbai_sku2) > 0 and len(mumbai_sku2_sales) > 0:
    stock_val = mumbai_sku2['stock'].iloc[0]
    avg_sales = mumbai_sku2_sales['units_sold'].mean()
    days_stock = stock_val / avg_sales
    print(f"Stock: {stock_val}, Avg Sales: {avg_sales:.1f}, Days: {days_stock:.1f}")
    print(f"Expected: HIGH stock, should recommend HOLD/NO_ACTION")

print("\nScenario B: Delhi + SKU8 (should be LOW stock)") 
delhi_sku8 = stock_df[(stock_df['product_id'] == 'SKU8') & (stock_df['city_name'].str.lower() == 'delhi')]
print(f"Delhi SKU8 stock: {delhi_sku8[['product_id', 'city_name', 'stock']].to_string()}")
delhi_sku8_sales = sales_df[(sales_df['product_id'] == 'SKU8') & (sales_df['city_name'].str.lower() == 'delhi')]
print(f"Delhi SKU8 sales records: {len(delhi_sku8_sales)}")
if len(delhi_sku8) > 0 and len(delhi_sku8_sales) > 0:
    stock_val = delhi_sku8['stock'].iloc[0]
    avg_sales = delhi_sku8_sales['units_sold'].mean()
    days_stock = stock_val / avg_sales
    print(f"Stock: {stock_val}, Avg Sales: {avg_sales:.1f}, Days: {days_stock:.1f}")
    print(f"Expected: LOW stock, should recommend RESTOCK/REORDER")
elif len(delhi_sku8_sales) == 0:
    print("No sales data for Delhi SKU8 - let's try a different product")

# Let's find a better low stock option
print("\n=== FINDING BEST LOW STOCK SCENARIO ===")
print("Calculating days of stock for all products...")

for _, stock_row in stock_df.iterrows():
    product_id = stock_row['product_id']
    city = stock_row['city_name']
    stock_val = stock_row['stock']
    
    # Find matching sales
    sales_data = sales_df[(sales_df['product_id'] == product_id) & 
                         (sales_df['city_name'].str.lower() == city.lower())]
    
    if len(sales_data) > 0:
        avg_sales = sales_data['units_sold'].mean()
        if avg_sales > 0:
            days_stock = stock_val / avg_sales
            if days_stock < 5:  # Less than 5 days = LOW stock
                print(f"LOW STOCK: {city} {product_id} - Stock: {stock_val}, Sales: {avg_sales:.1f}/day, Days: {days_stock:.1f}")