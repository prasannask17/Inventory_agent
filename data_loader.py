"""
Data loading and file management utilities
"""
import os
import json
import pandas as pd
from typing import Dict, List, Any, Optional
#from .models import QueryRequest
from models import QueryRequest

class DataLoader:
    """Handles loading of sales, stock, and metadata files"""
    
    def __init__(self):
        self.data_cache = {}
    
    def load_all_data(self) -> Dict[str, pd.DataFrame]:
        """Load sales, stock, and metadata from standard files"""
        data = {}
        
        try:
            # Load sales data
            sales_df = self._load_sales_data()
            if sales_df is not None:
                data['sales'] = sales_df
                print(f"Sales data loaded: {sales_df.shape}")
            
            # Load stock data
            stock_df = self._load_stock_data()
            if stock_df is not None:
                data['stock'] = stock_df
                print(f"Stock data loaded: {stock_df.shape}")
            
            # Load metadata (optional)
            meta_df = self._load_metadata()
            if meta_df is not None:
                data['meta'] = meta_df
                print(f"Metadata loaded: {len(meta_df)} products")
            
            return data
        
        except Exception as e:
            print(f"Error loading data: {e}")
            return {}
    
    def _load_sales_data(self) -> Optional[pd.DataFrame]:
        """Load sales data from various possible file locations"""
        sales_files = [
            'sales_sample.csv', 
            'Sales_sample.csv', 
            'sales.csv',
            'AI and Data Hiring - Sales - bquxjob_64ccd08e_199878ea096.csv',
            'inventory_agent/AI and Data Hiring - Sales - bquxjob_64ccd08e_199878ea096.csv'
        ]
        
        for filename in sales_files:
            if os.path.exists(filename):
                print(f"Loading sales data from: {filename}")
                return pd.read_csv(filename)
        
        print("Error: No sales data file found")
        return None
    
    def _load_stock_data(self) -> Optional[pd.DataFrame]:
        """Load stock data from various possible file locations"""
        stock_files = [
            'stock_sample.csv', 
            'Stock_sample.csv', 
            'stock.csv',
            'AI and Data Hiring - Stock - stock.csv',
            'inventory_agent/AI and Data Hiring - Stock - stock.csv'
        ]
        
        for filename in stock_files:
            if os.path.exists(filename):
                print(f"Loading stock data from: {filename}")
                return pd.read_csv(filename)
        
        print("Error: No stock data file found")
        return None
    
    def _load_metadata(self) -> Optional[pd.DataFrame]:
        """Load metadata from JSON files"""
        meta_files = [
            'meta.json', 
            'metadata.json', 
            'inventory_agent/meta.json', 
            'inventory_agent/metadata.json'
        ]
        
        for filename in meta_files:
            if os.path.exists(filename):
                print(f"Loading metadata from: {filename}")
                try:
                    with open(filename, 'r') as f:
                        meta_data = json.load(f)
                        lead_times = meta_data.get('lead_time_days', {})
                        return pd.DataFrame([
                            {'product_id': k, 'lead_time_days': v, 'safety_buffer_days': 3}
                            for k, v in lead_times.items()
                        ])
                except Exception as e:
                    print(f"Error loading metadata from {filename}: {e}")
                    continue
        
        print("No metadata file found - using defaults")
        return None

class QueryLoader:
    """Handles loading and parsing of query files"""
    
    @staticmethod
    def load_queries(query_file: str = "query.json") -> List[QueryRequest]:
        """Load query from JSON file - returns list of QueryRequest objects"""
        query_files = [
            query_file,
            f"inventory_agent/{query_file}",
            f"example_requests/{query_file}"
        ]
        
        for filepath in query_files:
            try:
                if os.path.exists(filepath):
                    with open(filepath, 'r') as f:
                        query_data = json.load(f)
                        print(f"Query loaded from {filepath}: {query_data}")
                        
                        # Handle array of queries
                        if isinstance(query_data, list):
                            return [QueryLoader._parse_query(q) for q in query_data]
                        else:
                            return [QueryLoader._parse_query(query_data)]
            except Exception as e:
                print(f"Error loading query from {filepath}: {e}")
                continue
        
        print(f"Query file not found in any expected locations")
        return []
    
    @staticmethod
    def _parse_query(query_dict: Dict[str, Any]) -> QueryRequest:
        """Parse dictionary into QueryRequest object"""
        return QueryRequest(
            city=query_dict.get('city', ''),
            skus=query_dict.get('skus', []),
            factors=query_dict.get('factors', []),
            description=query_dict.get('description', None)
        )