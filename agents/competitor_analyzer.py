# agents/competitor_analyzer.py
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

class CompetitorAnalyzer:
    def __init__(self, db_connection):
        self.db = db_connection
        
    def get_competitor_insights(self, product_id):
        """Analyze competitor pricing and stock levels"""
        query = f"""
            SELECT 
                competitor_name,
                competitor_price,
                competitor_stock,
                scraped_at
            FROM competitor_prices
            WHERE product_id = '{product_id}'
            AND scraped_at > datetime('now', '-1 hour')
            ORDER BY scraped_at DESC
        """
        df = pd.read_sql_query(query, self.db.conn)
        
        if df.empty:
            return {
                "avg_price": None,
                "min_price": None,
                "lowest_competitor": None,
                "total_competitors": 0,
                "stock_situation": "unknown"
            }
        
        insights = {
            "avg_price": float(df['competitor_price'].mean()),
            "min_price": float(df['competitor_price'].min()),
            "lowest_competitor": df.loc[df['competitor_price'].idxmin(), 'competitor_name'],
            "total_competitors": len(df['competitor_name'].unique()),
            "stock_situation": "aggressive" if df['competitor_stock'].mean() > 200 else "conservative"
        }
        
        # Detect price change patterns
        historical_query = f"""
            SELECT 
                competitor_price,
                scraped_at
            FROM competitor_prices
            WHERE product_id = '{product_id}'
            AND scraped_at > datetime('now', '-6 hours')
            ORDER BY scraped_at
        """
        hist_df = pd.read_sql_query(historical_query, self.db.conn)
        
        if len(hist_df) > 3:
            price_change = hist_df['competitor_price'].iloc[-1] - hist_df['competitor_price'].iloc[0]
            insights["price_trend"] = "increasing" if price_change > 0 else "decreasing" if price_change < 0 else "stable"
            insights["price_change_pct"] = round((price_change / hist_df['competitor_price'].iloc[0]) * 100, 2)
        else:
            insights["price_trend"] = "stable"
            insights["price_change_pct"] = 0
        
        return insights