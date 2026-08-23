# agents/demand_forecaster.py
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import StandardScaler
import pickle
import os
from datetime import datetime, timedelta

class DemandForecaster:
    def __init__(self, db_connection):
        self.db = db_connection
        self.model = None
        self.scaler = StandardScaler()
        self.model_path = "models/demand_model.pkl"
        
    def train_or_load(self):
        """Train on historical sales data or load saved model"""
        if os.path.exists(self.model_path):
            with open(self.model_path, 'rb') as f:
                self.model = pickle.load(f)
            print("✅ Loaded pre-trained demand model")
            return
        
        print("🔄 Training new demand model on historical data...")
        # Load sales data
        query = """
            SELECT 
                product_id,
                strftime('%w', sale_timestamp) as day_of_week,
                strftime('%H', sale_timestamp) as hour_of_day,
                SUM(quantity) as total_sales
            FROM sales
            WHERE sale_timestamp > datetime('now', '-30 days')
            GROUP BY product_id, day_of_week, hour_of_day
        """
        df = pd.read_sql_query(query, self.db.conn)
        
        if df.empty:
            print("⚠️ No historical data - using fallback logic")
            return
        
        # Feature engineering
        df['day_of_week'] = df['day_of_week'].astype(float)
        df['hour_of_day'] = df['hour_of_day'].astype(float)
        
        X = df[['day_of_week', 'hour_of_day']].values
        y = df['total_sales'].values
        
        # Scale features
        X_scaled = self.scaler.fit_transform(X)
        
        # Train model
        self.model = RandomForestRegressor(n_estimators=100, random_state=42)
        self.model.fit(X_scaled, y)
        
        # Save model
        os.makedirs("models", exist_ok=True)
        with open(self.model_path, 'wb') as f:
            pickle.dump(self.model, f)
        print("✅ Demand model trained and saved")
    
    def predict_demand(self, product_id, hours_ahead=6):
        """Predict demand for next X hours for a specific product"""
        if self.model is None:
            self.train_or_load()
        
        # If no model, use rule-based demand
        if self.model is None:
            return self._rule_based_demand(product_id)
        
        # Get current time features
        now = datetime.now()
        future_times = []
        for h in range(hours_ahead):
            future_time = now + timedelta(hours=h)
            future_times.append([
                future_time.weekday(),
                future_time.hour
            ])
        
        # Scale and predict
        future_scaled = self.scaler.transform(np.array(future_times))
        predictions = self.model.predict(future_scaled)
        
        # Demand for the product = average hourly sales * product popularity multiplier
        return float(np.mean(predictions) * 1.2)
    
    def _rule_based_demand(self, product_id):
        """Fallback when no ML model exists"""
        # Check current stock movement
        query = f"""
            SELECT COUNT(*) as daily_sales
            FROM sales
            WHERE product_id = '{product_id}'
            AND sale_timestamp > datetime('now', '-1 day')
        """
        df = pd.read_sql_query(query, self.db.conn)
        daily_sales = df['daily_sales'].iloc[0] if not df.empty else 5
        
        # Hourly demand = daily_sales / 24 * 1.5 (peak hour multiplier)
        return daily_sales / 24 * 1.5