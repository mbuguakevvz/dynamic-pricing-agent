# data_pipeline/database.py
import sqlite3
import pandas as pd
from datetime import datetime, timedelta
import random
import json
import os

class PricingDB:
    def __init__(self, db_path="data/pricing.db"):
        # Ensure data directory exists
        os.makedirs("data", exist_ok=True)
        self.conn = sqlite3.connect(db_path)
        self.cursor = self.conn.cursor()
        self._create_tables()
        
    def _create_tables(self):
        # Real-time inventory table
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS inventory (
                product_id TEXT PRIMARY KEY,
                sku TEXT,
                product_name TEXT,
                category TEXT,
                cost_price REAL,
                current_stock INTEGER,
                max_capacity INTEGER,
                last_updated TIMESTAMP
            )
        """)
        
        # Competitor pricing history
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS competitor_prices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id TEXT,
                competitor_name TEXT,
                competitor_price REAL,
                competitor_stock INTEGER,
                scraped_at TIMESTAMP,
                FOREIGN KEY (product_id) REFERENCES inventory(product_id)
            )
        """)
        
        # Sales/Transaction data (demand)
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS sales (
                transaction_id TEXT PRIMARY KEY,
                product_id TEXT,
                quantity INTEGER,
                price_sold REAL,
                sale_timestamp TIMESTAMP,
                customer_segment TEXT,
                FOREIGN KEY (product_id) REFERENCES inventory(product_id)
            )
        """)
        
        # Agent decisions log (this is your explainability gold)
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS pricing_decisions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id TEXT,
                old_price REAL,
                new_price REAL,
                justification TEXT,
                demand_forecast REAL,
                competitor_avg_price REAL,
                inventory_level INTEGER,
                decision_timestamp TIMESTAMP,
                human_approved INTEGER DEFAULT 0
            )
        """)
        
        self.conn.commit()
    
    def load_real_world_data(self):
        """Load UCI Online Retail dataset or generate realistic mock data"""
        try:
            # Option 1: If you downloaded the UCI dataset
            df = pd.read_csv("data/online_retail_II.csv")
            # Clean and filter to top 50 products
            top_products = df.groupby('StockCode').sum('Quantity').nlargest(50, 'Quantity').index
            product_df = df[df['StockCode'].isin(top_products)]
            
            # Populate inventory table
            for _, row in product_df.groupby('StockCode').first().iterrows():
                self.cursor.execute("""
                    INSERT OR REPLACE INTO inventory 
                    (product_id, sku, product_name, category, cost_price, current_stock, max_capacity, last_updated)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    row['StockCode'],
                    row['StockCode'],
                    row['Description'][:50],
                    row.get('Category', 'Electronics'),
                    round(random.uniform(1.99, 49.99), 2),
                    random.randint(50, 500),
                    random.randint(500, 2000),
                    datetime.now()
                ))
            print(f"✅ Loaded {len(top_products)} real products from UCI dataset")
            
        except FileNotFoundError:
            print("⚠️ UCI dataset not found. Generating realistic mock data...")
            self._generate_mock_data()
        
        self.conn.commit()
    
    def _generate_mock_data(self):
        """Realistic e-commerce data generator - FIXED VERSION"""
        products = [
            {"id": "SKU-1001", "name": "Wireless Headphones Pro", "category": "Electronics", "cost": 25.00},
            {"id": "SKU-1002", "name": "Smart Fitness Tracker", "category": "Wearables", "cost": 15.50},
            {"id": "SKU-1003", "name": "Portable Power Bank 20000mAh", "category": "Accessories", "cost": 10.00},
            {"id": "SKU-1004", "name": "USB-C Hub 7-in-1", "category": "Computer", "cost": 18.75},
            {"id": "SKU-1005", "name": "Bluetooth Speaker Max", "category": "Audio", "cost": 30.00},
            {"id": "SKU-1006", "name": "Smart LED Light Bulbs (4-pack)", "category": "Home", "cost": 12.00},
            {"id": "SKU-1007", "name": "Stainless Steel Water Bottle", "category": "Kitchen", "cost": 8.00},
            {"id": "SKU-1008", "name": "Yoga Mat Premium", "category": "Fitness", "cost": 14.00},
            {"id": "SKU-1009", "name": "Mechanical Keyboard RGB", "category": "Computer", "cost": 45.00},
            {"id": "SKU-1010", "name": "Wireless Charging Pad", "category": "Accessories", "cost": 9.00}
        ]
        
        # Clear existing data first to avoid UNIQUE constraint errors
        self.cursor.execute("DELETE FROM pricing_decisions")
        self.cursor.execute("DELETE FROM sales")
        self.cursor.execute("DELETE FROM competitor_prices")
        self.cursor.execute("DELETE FROM inventory")
        
        transaction_counter = 0
        
        for p in products:
            stock = random.randint(50, 800)
            # Insert product
            self.cursor.execute("""
                INSERT INTO inventory 
                (product_id, sku, product_name, category, cost_price, current_stock, max_capacity, last_updated)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                p["id"], p["id"], p["name"], p["category"], p["cost"],
                stock, int(stock * 2.5), datetime.now()
            ))
            
            # Generate competitor prices for each product
            for competitor in ["Amazon", "Walmart", "BestBuy"]:
                competitor_price = round(p["cost"] * random.uniform(1.8, 2.8), 2)
                competitor_stock = random.randint(0, 300)
                self.cursor.execute("""
                    INSERT INTO competitor_prices (product_id, competitor_name, competitor_price, competitor_stock, scraped_at)
                    VALUES (?, ?, ?, ?, ?)
                """, (p["id"], competitor, competitor_price, competitor_stock, datetime.now()))
            
            # Generate 50 sales transactions per product
            for i in range(50):
                transaction_counter += 1
                sale_date = datetime.now() - timedelta(days=random.randint(0, 30))
                quantity = random.randint(1, 5)
                price_sold = round(p["cost"] * random.uniform(1.5, 2.5), 2)
                segment = random.choice(["Premium", "Standard", "B2B"])
                # Use counter for unique transaction ID
                transaction_id = f"TXN-{int(datetime.now().timestamp())}-{transaction_counter}"
                self.cursor.execute("""
                    INSERT INTO sales (transaction_id, product_id, quantity, price_sold, sale_timestamp, customer_segment)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (transaction_id, p["id"], quantity, price_sold, sale_date, segment))
        
        self.conn.commit()
        print(f"✅ Generated {len(products)} products with competitor entries and {transaction_counter} sales records")