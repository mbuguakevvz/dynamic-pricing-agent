# agents/advanced_forecaster.py
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import TimeSeriesSplit
import pickle
import os
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings('ignore')

class AdvancedDemandForecaster:
    """
    Advanced demand forecasting with ensemble methods
    Features:
    - Multiple ML models (Random Forest, Gradient Boosting)
    - Time series cross-validation
    - Feature engineering (trend, seasonality, holidays)
    - Model confidence intervals
    """
    
    def __init__(self, db_connection):
        self.db = db_connection
        self.models = {}
        self.scaler = StandardScaler()
        self.feature_importance = None
        self.model_path = "models/advanced_demand_model.pkl"
        self.metrics = {}
        
    def engineer_features(self, df):
        """Create advanced features for better predictions"""
        df = df.copy()
        
        # Time features
        df['timestamp'] = pd.to_datetime(df['sale_timestamp'])
        df['hour'] = df['timestamp'].dt.hour
        df['day_of_week'] = df['timestamp'].dt.dayofweek
        df['month'] = df['timestamp'].dt.month
        df['quarter'] = df['timestamp'].dt.quarter
        df['weekend'] = df['day_of_week'].isin([5, 6]).astype(int)
        
        # Cyclical encoding for time features
        df['hour_sin'] = np.sin(2 * np.pi * df['hour'] / 24)
        df['hour_cos'] = np.cos(2 * np.pi * df['hour'] / 24)
        df['day_sin'] = np.sin(2 * np.pi * df['day_of_week'] / 7)
        df['day_cos'] = np.cos(2 * np.pi * df['day_of_week'] / 7)
        
        # Rolling statistics
        df['rolling_7d_avg'] = df.groupby('product_id')['quantity'].transform(
            lambda x: x.rolling(7, min_periods=1).mean()
        )
        df['rolling_7d_std'] = df.groupby('product_id')['quantity'].transform(
            lambda x: x.rolling(7, min_periods=1).std().fillna(0)
        )
        
        # Product popularity
        product_avg = df.groupby('product_id')['quantity'].transform('mean')
        df['relative_popularity'] = df['quantity'] / (product_avg + 1)
        
        return df
    
    def train_ensemble(self):
        """Train multiple models and combine them"""
        print("🧠 Training advanced demand forecasting ensemble...")
        
        # Load historical data
        query = """
            SELECT 
                product_id,
                sale_timestamp,
                SUM(quantity) as quantity
            FROM sales
            GROUP BY product_id, sale_timestamp
            ORDER BY sale_timestamp
        """
        df = pd.read_sql_query(query, self.db.conn)
        
        if df.empty:
            print("⚠️ No historical data available")
            return
        
        # Feature engineering
        df = self.engineer_features(df)
        
        # Prepare features
        feature_cols = ['hour', 'day_of_week', 'month', 'quarter', 'weekend',
                       'hour_sin', 'hour_cos', 'day_sin', 'day_cos',
                       'rolling_7d_avg', 'rolling_7d_std']
        
        # Filter valid rows
        df = df.dropna(subset=feature_cols)
        
        if len(df) < 50:
            print("⚠️ Insufficient data for advanced model")
            return
        
        X = df[feature_cols].values
        y = df['quantity'].values
        
        # Scale features
        X_scaled = self.scaler.fit_transform(X)
        
        # Time series cross-validation
        tscv = TimeSeriesSplit(n_splits=3)
        
        # Train multiple models
        models = {
            'random_forest': RandomForestRegressor(
                n_estimators=200,
                max_depth=15,
                min_samples_split=5,
                random_state=42,
                n_jobs=-1
            ),
            'gradient_boosting': GradientBoostingRegressor(
                n_estimators=150,
                learning_rate=0.1,
                max_depth=5,
                random_state=42
            )
        }
        
        predictions = {}
        
        for name, model in models.items():
            # Cross-validation
            cv_scores = []
            for train_idx, val_idx in tscv.split(X_scaled):
                X_train, X_val = X_scaled[train_idx], X_scaled[val_idx]
                y_train, y_val = y[train_idx], y[val_idx]
                
                model.fit(X_train, y_train)
                score = model.score(X_val, y_val)
                cv_scores.append(score)
            
            # Train on full dataset
            model.fit(X_scaled, y)
            self.models[name] = model
            self.metrics[name] = {
                'cv_mean': np.mean(cv_scores),
                'cv_std': np.std(cv_scores)
            }
            
            print(f"✅ {name}: R² = {np.mean(cv_scores):.3f} (±{np.std(cv_scores):.3f})")
        
        # Feature importance
        self.feature_importance = {
            'features': feature_cols,
            'importance': self.models['random_forest'].feature_importances_
        }
        
        # Save model
        os.makedirs("models", exist_ok=True)
        with open(self.model_path, 'wb') as f:
            pickle.dump({
                'models': self.models,
                'scaler': self.scaler,
                'metrics': self.metrics,
                'feature_importance': self.feature_importance
            }, f)
        
        print("✅ Advanced demand forecasting model trained and saved")
    
    def predict(self, product_id, hours_ahead=24):
        """Predict demand for the next N hours"""
        if not self.models:
            if os.path.exists(self.model_path):
                with open(self.model_path, 'rb') as f:
                    data = pickle.load(f)
                    self.models = data['models']
                    self.scaler = data['scaler']
                    self.metrics = data['metrics']
                    self.feature_importance = data['feature_importance']
            else:
                self.train_ensemble()
        
        if not self.models:
            return self._fallback_predict(product_id)
        
        # Generate future timestamps
        now = datetime.now()
        future_data = []
        
        for i in range(hours_ahead):
            future_time = now + timedelta(hours=i)
            future_data.append({
                'hour': future_time.hour,
                'day_of_week': future_time.weekday(),
                'month': future_time.month,
                'quarter': (future_time.month - 1) // 3 + 1,
                'weekend': 1 if future_time.weekday() in [5, 6] else 0,
                'hour_sin': np.sin(2 * np.pi * future_time.hour / 24),
                'hour_cos': np.cos(2 * np.pi * future_time.hour / 24),
                'day_sin': np.sin(2 * np.pi * future_time.weekday() / 7),
                'day_cos': np.cos(2 * np.pi * future_time.weekday() / 7),
            })
        
        df_future = pd.DataFrame(future_data)
        
        # Get historical average for this product
        query = f"""
            SELECT AVG(quantity) as avg_qty
            FROM sales
            WHERE product_id = '{product_id}'
        """
        avg_df = pd.read_sql_query(query, self.db.conn)
        avg_quantity = avg_df['avg_qty'].iloc[0] if not avg_df.empty else 5
        
        # Add rolling averages (using historical data)
        df_future['rolling_7d_avg'] = avg_quantity
        df_future['rolling_7d_std'] = avg_quantity * 0.2
        
        # Feature columns
        feature_cols = ['hour', 'day_of_week', 'month', 'quarter', 'weekend',
                       'hour_sin', 'hour_cos', 'day_sin', 'day_cos',
                       'rolling_7d_avg', 'rolling_7d_std']
        
        X_future = df_future[feature_cols].values
        X_future_scaled = self.scaler.transform(X_future)
        
        # Get predictions from all models
        all_predictions = []
        for name, model in self.models.items():
            pred = model.predict(X_future_scaled)
            all_predictions.append(pred)
        
        # Ensemble prediction (average with confidence)
        ensemble_pred = np.mean(all_predictions, axis=0)
        ensemble_std = np.std(all_predictions, axis=0)
        
        # Adjust for product popularity
        product_multiplier = self._get_product_multiplier(product_id)
        final_predictions = ensemble_pred * product_multiplier
        
        return {
            'forecast': float(np.mean(final_predictions)),
            'confidence_interval': {
                'lower': float(np.mean(final_predictions - ensemble_std)),
                'upper': float(np.mean(final_predictions + ensemble_std))
            },
            'model_performance': self.metrics,
            'feature_importance': self.feature_importance
        }
    
    def _get_product_multiplier(self, product_id):
        """Get product-specific multiplier based on historical sales"""
        query = f"""
            SELECT AVG(quantity) as avg_qty
            FROM sales
            WHERE product_id = '{product_id}'
            AND sale_timestamp > datetime('now', '-30 days')
        """
        df = pd.read_sql_query(query, self.db.conn)
        avg = df['avg_qty'].iloc[0] if not df.empty else 5
        return avg / 5  # Baseline average = 5 units
    
    def _fallback_predict(self, product_id):
        """Fallback prediction method"""
        query = f"""
            SELECT 
                COUNT(*) * 1.0 / 24 as hourly_rate
            FROM sales
            WHERE product_id = '{product_id}'
            AND sale_timestamp > datetime('now', '-7 days')
        """
        df = pd.read_sql_query(query, self.db.conn)
        rate = df['hourly_rate'].iloc[0] if not df.empty else 2
        return {
            'forecast': rate * 1.2,
            'confidence_interval': {'lower': rate * 0.8, 'upper': rate * 1.6},
            'model_performance': {},
            'feature_importance': []
        }