# agents/pricing_agent.py
import pandas as pd
import numpy as np
from datetime import datetime
import json

class PricingAgent:
    def __init__(self, db_connection, demand_forecaster, competitor_analyzer):
        self.db = db_connection
        self.demand_forecaster = demand_forecaster
        self.competitor_analyzer = competitor_analyzer
        
    def optimize_price(self, product_id):
        """Main entry point - decides the optimal price"""
        # Step 1: Get current product info
        query = f"""
            SELECT product_name, category, cost_price, current_stock, max_capacity
            FROM inventory WHERE product_id = '{product_id}'
        """
        product_df = pd.read_sql_query(query, self.db.conn)
        if product_df.empty:
            return {"error": "Product not found"}
        
        product = product_df.iloc[0]
        current_price = self._get_current_price(product_id)
        
        # Step 2: Get demand forecast
        demand_forecast = self.demand_forecaster.predict_demand(product_id, hours_ahead=6)
        
        # Step 3: Get competitor insights
        competitor_data = self.competitor_analyzer.get_competitor_insights(product_id)
        
        # Step 4: Calculate optimal price using business rules
        optimal_price = self._calculate_optimal_price(
            product=product,
            current_price=current_price,
            demand_forecast=demand_forecast,
            competitor_data=competitor_data
        )
        
        # Step 5: Generate explanation
        justification = self._generate_justification(
            product=product,
            old_price=current_price,
            new_price=optimal_price,
            demand_forecast=demand_forecast,
            competitor_data=competitor_data,
            inventory_level=product['current_stock']
        )
        
        # Step 6: Log decision
        self._log_decision(product_id, current_price, optimal_price, justification, demand_forecast, competitor_data)
        
        return {
            "product_id": product_id,
            "product_name": product['product_name'],
            "old_price": round(current_price, 2),
            "new_price": round(optimal_price, 2),
            "action": "increase" if optimal_price > current_price else "decrease" if optimal_price < current_price else "hold",
            "business_justification": justification,
            "demand_forecast": demand_forecast,
            "competitor_avg": competitor_data.get('avg_price', 0),
            "inventory_level": product['current_stock'],
            "confidence_score": self._calculate_confidence(product, optimal_price, competitor_data)
        }
    
    def _get_current_price(self, product_id):
        """Get current price from latest sales or fallback to cost*2.5"""
        query = f"""
            SELECT price_sold FROM sales 
            WHERE product_id = '{product_id}' 
            ORDER BY sale_timestamp DESC LIMIT 1
        """
        df = pd.read_sql_query(query, self.db.conn)
        if not df.empty:
            return df['price_sold'].iloc[0]
        
        # Fallback: cost * 2.5
        cost_query = f"SELECT cost_price FROM inventory WHERE product_id = '{product_id}'"
        cost_df = pd.read_sql_query(cost_query, self.db.conn)
        return cost_df['cost_price'].iloc[0] * 2.5
    
    def _calculate_optimal_price(self, product, current_price, demand_forecast, competitor_data):
        """The brain - combines all factors"""
        cost = product['cost_price']
        stock_pct = product['current_stock'] / product['max_capacity']
        competitor_avg = competitor_data.get('avg_price', current_price)
        
        # Base price = cost + 60% margin (your minimum acceptable)
        base_price = cost * 1.6
        
        # Factor 1: Demand surge (0.8 to 1.3 multiplier)
        if demand_forecast > 15:
            demand_multiplier = 1.3
        elif demand_forecast > 8:
            demand_multiplier = 1.1
        else:
            demand_multiplier = 0.9
        
        # Factor 2: Inventory clearance (0.7 to 1.0)
        if stock_pct > 0.8:
            inventory_multiplier = 0.85
        elif stock_pct < 0.3:
            inventory_multiplier = 1.2
        else:
            inventory_multiplier = 1.0
        
        # Factor 3: Competitor positioning
        if competitor_data.get('total_competitors', 0) > 2:
            if competitor_avg > 0:
                competitor_multiplier = min(1.15, competitor_avg / current_price)
            else:
                competitor_multiplier = 1.0
        else:
            competitor_multiplier = 1.1
        
        # Combine factors
        optimal_price = base_price * demand_multiplier * inventory_multiplier * competitor_multiplier
        
        # Ensure price is within 10% of competitors
        if competitor_avg > 0:
            optimal_price = min(optimal_price, competitor_avg * 1.10)
            optimal_price = max(optimal_price, competitor_avg * 0.85)
        
        # Ensure you're not selling below cost
        optimal_price = max(optimal_price, cost * 1.2)
        
        return round(optimal_price, 2)
    
    def _generate_justification(self, product, old_price, new_price, demand_forecast, competitor_data, inventory_level):
        """Generate human-readable explanation"""
        price_change = new_price - old_price
        change_pct = (price_change / old_price) * 100 if old_price > 0 else 0
        
        parts = []
        
        # Demand justification
        if demand_forecast > 15:
            parts.append(f"High demand forecast predicts {int(demand_forecast)} units/hour (40% above average)")
        elif demand_forecast < 5:
            parts.append(f"Low demand forecast ({int(demand_forecast)} units/hour) suggests clearance opportunity")
        
        # Inventory justification
        stock_pct = (inventory_level / product['max_capacity']) * 100
        if stock_pct > 80:
            parts.append(f"Inventory at {int(stock_pct)}% capacity - need to reduce stock levels")
        elif stock_pct < 30:
            parts.append(f"Inventory limited at {int(stock_pct)}% - price premium justified")
        
        # Competitor justification
        if competitor_data.get('total_competitors', 0) > 0:
            if competitor_data.get('price_trend') == 'decreasing':
                parts.append(f"Competitors dropping prices (avg ${competitor_data.get('avg_price', 0):.2f}) - adjusting to stay competitive")
            elif competitor_data.get('price_trend') == 'increasing':
                parts.append(f"Competitor prices rising - opportunity to capture margin")
            else:
                parts.append(f"Competitor avg price: ${competitor_data.get('avg_price', 0):.2f} - maintaining market parity")
        
        # Action justification
        if new_price > old_price:
            parts.append(f"Increasing by ${abs(price_change):.2f} ({abs(change_pct):.1f}%) to capitalize on demand signals")
        elif new_price < old_price:
            parts.append(f"Decreasing by ${abs(price_change):.2f} ({abs(change_pct):.1f}%) to stimulate sales and compete")
        else:
            parts.append("Price maintained - current position optimal")
        
        return ". ".join(parts) + "."
    
    def _calculate_confidence(self, product, optimal_price, competitor_data):
        """Confidence score 0-1"""
        confidence = 0.7
        
        if competitor_data.get('total_competitors', 0) > 2:
            confidence += 0.15
        
        if optimal_price < product['cost_price'] * 1.3:
            confidence -= 0.2
        
        if product['current_stock'] / product['max_capacity'] > 0.9:
            confidence += 0.1
        
        return round(min(1.0, max(0.0, confidence)), 2)
    
    def _log_decision(self, product_id, old_price, new_price, justification, demand_forecast, competitor_data):
        """Log to database for audit trail"""
        # Get current inventory
        query = f"SELECT current_stock FROM inventory WHERE product_id = '{product_id}'"
        df = pd.read_sql_query(query, self.db.conn)
        inventory_level = df['current_stock'].iloc[0] if not df.empty else 0
        
        self.db.cursor.execute("""
            INSERT INTO pricing_decisions 
            (product_id, old_price, new_price, justification, demand_forecast, competitor_avg_price, inventory_level, decision_timestamp)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            product_id, old_price, new_price, justification,
            demand_forecast,
            competitor_data.get('avg_price', 0),
            inventory_level,
            datetime.now()
        ))
        
        self.db.conn.commit()