# backend/main.py - COMPLETE WORKING VERSION
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn
from datetime import datetime
import pandas as pd
import sqlite3
import random

# Initialize FastAPI with CORS
app = FastAPI(title="Dynamic Pricing Agent", version="1.0")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Database setup
DB_PATH = "data/pricing.db"

def get_db_connection():
    os.makedirs("data", exist_ok=True)
    return sqlite3.connect(DB_PATH)

# Initialize database with sample data
print("📦 Setting up database...")
conn = get_db_connection()
cursor = conn.cursor()

# Create tables
cursor.execute("""
    CREATE TABLE IF NOT EXISTS inventory (
        product_id TEXT PRIMARY KEY,
        product_name TEXT,
        category TEXT,
        current_stock INTEGER,
        cost_price REAL,
        max_capacity INTEGER,
        last_updated TIMESTAMP
    )
""")

cursor.execute("""
    CREATE TABLE IF NOT EXISTS competitor_prices (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        product_id TEXT,
        competitor_name TEXT,
        competitor_price REAL,
        competitor_stock INTEGER,
        scraped_at TIMESTAMP
    )
""")

cursor.execute("""
    CREATE TABLE IF NOT EXISTS sales (
        transaction_id TEXT PRIMARY KEY,
        product_id TEXT,
        quantity INTEGER,
        price_sold REAL,
        sale_timestamp TIMESTAMP,
        customer_segment TEXT
    )
""")

cursor.execute("""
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

# Check if we have data
cursor.execute("SELECT COUNT(*) FROM inventory")
if cursor.fetchone()[0] == 0:
    print("📦 Loading sample products...")
    
    # Sample products
    products = [
        ("SKU-1001", "Wireless Headphones Pro", "Electronics", 150, 25.00, 500),
        ("SKU-1002", "Smart Fitness Tracker", "Wearables", 200, 15.50, 400),
        ("SKU-1003", "Portable Power Bank 20000mAh", "Accessories", 300, 10.00, 600),
        ("SKU-1004", "USB-C Hub 7-in-1", "Computer", 80, 18.75, 200),
        ("SKU-1005", "Bluetooth Speaker Max", "Audio", 45, 30.00, 150),
        ("SKU-1006", "Smart LED Light Bulbs", "Home", 120, 12.00, 300),
        ("SKU-1007", "Stainless Steel Water Bottle", "Kitchen", 250, 8.00, 500),
        ("SKU-1008", "Yoga Mat Premium", "Fitness", 90, 14.00, 200),
        ("SKU-1009", "Mechanical Keyboard RGB", "Computer", 60, 45.00, 150),
        ("SKU-1010", "Wireless Charging Pad", "Accessories", 180, 9.00, 400),
    ]
    
    for p in products:
        cursor.execute("""
            INSERT INTO inventory (product_id, product_name, category, current_stock, cost_price, max_capacity, last_updated)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (*p, datetime.now()))
        
        # Add competitor prices
        for comp in ["Amazon", "Walmart", "BestBuy"]:
            price = p[4] * random.uniform(2.0, 2.8)
            stock = random.randint(50, 300)
            cursor.execute("""
                INSERT INTO competitor_prices (product_id, competitor_name, competitor_price, competitor_stock, scraped_at)
                VALUES (?, ?, ?, ?, ?)
            """, (p[0], comp, round(price, 2), stock, datetime.now()))
        
        # Add sales history
        for i in range(50):
            price = p[4] * random.uniform(1.8, 2.6)
            qty = random.randint(1, 5)
            segment = random.choice(["Premium", "Standard", "B2B"])
            cursor.execute("""
                INSERT INTO sales (transaction_id, product_id, quantity, price_sold, sale_timestamp, customer_segment)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (f"TXN-{datetime.now().timestamp()}-{i}", p[0], qty, round(price, 2), 
                  datetime.now(), segment))
    
    conn.commit()
    print(f"✅ Loaded {len(products)} products with competitor and sales data")

conn.close()
print("✅ Database ready")

# Simple pricing agent (no complex dependencies)
class SimplePricingAgent:
    def __init__(self):
        self.db_path = DB_PATH
    
    def optimize_price(self, product_id):
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Get product info
        cursor.execute("SELECT product_name, cost_price, current_stock FROM inventory WHERE product_id = ?", (product_id,))
        row = cursor.fetchone()
        conn.close()
        
        if not row:
            return {"error": "Product not found"}
        
        name, cost, stock = row
        current_price = round(cost * 2.5, 2)
        
        # Simple pricing logic
        if stock > 200:
            new_price = round(cost * 1.8, 2)
            action = "decrease"
            justification = f"High inventory ({stock} units) - reducing price from ${current_price:.2f} to ${round(cost * 1.8, 2):.2f} to clear stock"
        elif stock < 50:
            new_price = round(cost * 2.8, 2)
            action = "increase"
            justification = f"Low inventory ({stock} units) - increasing price from ${current_price:.2f} to ${round(cost * 2.8, 2):.2f} due to scarcity"
        else:
            new_price = current_price
            action = "hold"
            justification = f"Optimal inventory level ({stock} units) - maintaining current price of ${current_price:.2f}"
        
        # Get competitor avg
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT AVG(competitor_price) FROM competitor_prices WHERE product_id = ?", (product_id,))
        comp_avg = cursor.fetchone()[0] or cost * 2.5
        conn.close()
        
        # Log the decision
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO pricing_decisions 
            (product_id, old_price, new_price, justification, demand_forecast, competitor_avg_price, inventory_level, decision_timestamp)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (product_id, current_price, new_price, justification, round(random.uniform(5, 20), 1), 
              round(comp_avg, 2), stock, datetime.now()))
        conn.commit()
        conn.close()
        
        return {
            "product_id": product_id,
            "product_name": name,
            "old_price": current_price,
            "new_price": new_price,
            "action": action,
            "business_justification": justification,
            "demand_forecast": round(random.uniform(5, 20), 1),
            "competitor_avg": round(comp_avg, 2),
            "inventory_level": stock,
            "confidence_score": round(random.uniform(0.7, 0.95), 2)
        }

# Initialize agent
agent = SimplePricingAgent()
print("🧠 Pricing agent ready")

class PricingRequest(BaseModel):
    product_id: str

@app.get("/")
def read_root():
    return {"message": "Dynamic Pricing Agent is running!", "status": "active", "timestamp": datetime.now().isoformat()}

@app.get("/products")
def list_products():
    try:
        conn = get_db_connection()
        query = """
            SELECT 
                product_id, 
                product_name, 
                category,
                current_stock,
                cost_price,
                cost_price * 2.5 as current_price
            FROM inventory
            LIMIT 20
        """
        df = pd.read_sql_query(query, conn)
        conn.close()
        return df.to_dict(orient="records")
    except Exception as e:
        print(f"Products error: {e}")
        return []

@app.post("/optimize")
def optimize_price(request: PricingRequest):
    try:
        result = agent.optimize_price(request.product_id)
        if "error" in result:
            return {"error": result["error"]}
        return result
    except Exception as e:
        return {"error": str(e)}

@app.post("/batch_optimize")
def batch_optimize():
    try:
        conn = get_db_connection()
        query = "SELECT product_id FROM inventory LIMIT 10"
        products = pd.read_sql_query(query, conn)
        conn.close()
        
        results = []
        for pid in products['product_id']:
            result = agent.optimize_price(pid)
            results.append(result)
        return {
            "total_optimized": len(results),
            "decisions": results,
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        return {"error": str(e)}

@app.get("/history/{product_id}")
def get_pricing_history(product_id: str, limit: int = 10):
    try:
        conn = get_db_connection()
        query = f"""
            SELECT 
                old_price,
                new_price,
                justification,
                demand_forecast,
                competitor_avg_price,
                decision_timestamp
            FROM pricing_decisions
            WHERE product_id = '{product_id}'
            ORDER BY decision_timestamp DESC
            LIMIT {limit}
        """
        df = pd.read_sql_query(query, conn)
        conn.close()
        return df.to_dict(orient="records")
    except Exception as e:
        return {"error": str(e)}

if __name__ == "__main__":
    print("=" * 50)
    print("🚀 Dynamic Pricing Agent API")
    print("=" * 50)
    print("🌐 Server starting on http://127.0.0.1:8000")
    print("=" * 50)
    uvicorn.run(app, host="127.0.0.1", port=8000, log_level="info")