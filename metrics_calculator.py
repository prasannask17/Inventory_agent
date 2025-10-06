"""
Metrics calculation and data analysis engine
"""
import pandas as pd
import numpy as np
from datetime import datetime
from typing import Dict, List, Any, Optional
#from .models import InventoryMetrics, QueryRequest
from models import InventoryMetrics, QueryRequest

class MetricsCalculator:
    """Computes inventory metrics from sales and stock data"""
    
    def compute_metrics(self, data: Dict[str, pd.DataFrame], query: QueryRequest) -> List[InventoryMetrics]:
        """Compute compact aggregates locally"""
        
        if 'sales' not in data or 'stock' not in data:
            print("Missing required data files")
            return []
        
        sales_df = data['sales'].copy()
        stock_df = data['stock'].copy()
        meta_df = data.get('meta', pd.DataFrame())
        
        print(f"Sales columns: {list(sales_df.columns)}")
        print(f"Stock columns: {list(stock_df.columns)}")
        
        # Identify columns flexibly
        product_col = self._find_column(sales_df, ['product_id', 'sku', 'product', 'item'])
        city_col = self._find_column(sales_df, ['city_name', 'city', 'location', 'region'])
        sales_col = self._find_column(sales_df, ['units_sold', 'sales', 'sold', 'units', 'quantity'])
        date_col = self._find_column(sales_df, ['date', 'time', 'day'])
        
        if not product_col or not sales_col:
            print("Error: Could not identify required columns")
            return []
        
        # Convert date column if found
        if date_col:
            sales_df[date_col] = pd.to_datetime(sales_df[date_col], errors='coerce')
        
        # Apply query filters
        sales_df, stock_df = self._apply_query_filters(sales_df, stock_df, query, product_col, city_col)
        
        if len(sales_df) == 0:
            print("No data remaining after applying filters")
            return []
        
        print(f"Filtered data - Sales: {sales_df.shape}, Stock: {stock_df.shape}")
        
        # Compute metrics for each product-city combination
        return self._compute_product_metrics(
            sales_df, stock_df, meta_df,
            product_col, city_col, sales_col, date_col
        )
    
    def _find_column(self, df: pd.DataFrame, keywords: List[str]) -> Optional[str]:
        """Find column that matches any of the keywords"""
        for col in df.columns:
            if any(keyword in col.lower() for keyword in keywords):
                return col
        return None
    
    def _apply_query_filters(self, sales_df: pd.DataFrame, stock_df: pd.DataFrame, 
                            query: QueryRequest, product_col: str, city_col: str) -> tuple:
        """Apply city and SKU filters from query"""
        
        print(f"\nApplying filters from query: {query}")
        print(f"Unique cities in sales data: {sales_df[city_col].unique() if city_col else 'No city column'}")
        print(f"Unique products in sales data: {sales_df[product_col].unique()[:10] if product_col else 'No product column'}...")
        
        # Apply city filter
        if query.city:
            print(f"Looking for city: '{query.city}'")
            if city_col:
                original_count = len(sales_df)
                sales_df = sales_df[sales_df[city_col].str.lower() == query.city.lower()]
                print(f"Sales data after city filter: {len(sales_df)} rows (was {original_count})")
                
                stock_df = self._filter_stock_by_city(stock_df, query.city)
                print(f"Stock data after city filter: {len(stock_df)} rows")
        
        # Apply SKU filter
        if query.skus:
            print(f"Looking for SKUs: {query.skus}")
            normalized_skus = self._normalize_skus(query.skus)
            print(f"Normalized SKU search list: {normalized_skus}")
            
            original_count = len(sales_df)
            sales_df = sales_df[sales_df[product_col].isin(normalized_skus)]
            print(f"Sales data after SKU filter: {len(sales_df)} rows (was {original_count})")
            
            stock_df = self._filter_stock_by_skus(stock_df, normalized_skus)
            print(f"Stock data after SKU filter: {len(stock_df)} rows")
        
        return sales_df, stock_df
    
    def _normalize_skus(self, skus: List[str]) -> List[str]:
        """Handle different SKU formats (SKU-2 vs SKU2)"""
        normalized = []
        for sku in skus:
            normalized.append(sku)  # Original format
            normalized.append(sku.replace('-', ''))  # Remove hyphens
            normalized.append(sku.replace('_', ''))  # Remove underscores
        return normalized
    
    def _filter_stock_by_city(self, stock_df: pd.DataFrame, city: str) -> pd.DataFrame:
        """Filter stock data by city (case-insensitive)"""
        city_col = self._find_column(stock_df, ['city_name', 'city', 'location', 'region'])
        if city_col:
            return stock_df[stock_df[city_col].str.lower() == city.lower()]
        return stock_df
    
    def _filter_stock_by_skus(self, stock_df: pd.DataFrame, normalized_skus: List[str]) -> pd.DataFrame:
        """Filter stock data by normalized SKUs"""
        product_col = self._find_column(stock_df, ['product_id', 'sku', 'product', 'item'])
        if product_col:
            return stock_df[stock_df[product_col].isin(normalized_skus)]
        return stock_df
    
    def _compute_product_metrics(self, sales_df: pd.DataFrame, stock_df: pd.DataFrame,
                                meta_df: pd.DataFrame, product_col: str, city_col: str,
                                sales_col: str, date_col: str) -> List[InventoryMetrics]:
        """Compute metrics for each product-city combination"""
        
        metrics = []
        group_cols = [product_col]
        if city_col:
            group_cols.append(city_col)
        
        for group_values, group in sales_df.groupby(group_cols):
            if isinstance(group_values, tuple):
                product_id = group_values[0]
                city = group_values[1] if len(group_values) > 1 else "Default_City"
            else:
                product_id = group_values
                city = "Default_City"
            
            # Calculate core metrics
            avg_daily_sales = group[sales_col].mean()
            current_stock = self._get_stock_for_product(stock_df, product_id, city)
            days_of_stock = current_stock / avg_daily_sales if avg_daily_sales > 0 else 0
            
            # Get metadata
            lead_time_days, safety_buffer_days = self._get_metadata(meta_df, product_id)
            
            # Calculate trend and seasonality factors
            trend_factor = self._calculate_trend(group, date_col, sales_col)
            seasonality_factor = self._calculate_seasonality()
            
            metrics.append(InventoryMetrics(
                product_id=str(product_id),
                city=str(city),
                avg_daily_sales=float(avg_daily_sales),
                current_stock=int(current_stock),
                days_of_stock=float(days_of_stock),
                lead_time_days=int(lead_time_days),
                safety_buffer_days=int(safety_buffer_days),
                trend_factor=float(trend_factor),
                seasonality_factor=float(seasonality_factor)
            ))
        
        print(f"Computed metrics for {len(metrics)} product-city combinations")
        return metrics
    
    def _get_stock_for_product(self, stock_df: pd.DataFrame, product_id: str, city: str) -> int:
        """Get current stock for a specific product and city"""
        product_col = s