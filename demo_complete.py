# demo_complete.py - Complete product demo
import requests
import time
import pandas as pd
from datetime import datetime
import os
import json

class PricingAgentDemo:
    def __init__(self, api_url="http://localhost:8000"):
        self.api_url = api_url
        self.results = []
        
    def check_health(self):
        """Check if the API is running"""
        try:
            resp = requests.get(f"{self.api_url}/")
            return resp.status_code == 200
        except:
            return False
    
    def get_products(self):
        """Fetch all products"""
        resp = requests.get(f"{self.api_url}/products")
        if resp.status_code == 200:
            return resp.json()
        return []
    
    def optimize_product(self, product_id):
        """Optimize a single product"""
        resp = requests.post(
            f"{self.api_url}/optimize",
            json={"product_id": product_id}
        )
        if resp.status_code == 200:
            return resp.json()
        return {"error": "Failed"}
    
    def batch_optimize(self):
        """Run batch optimization"""
        resp = requests.post(f"{self.api_url}/batch_optimize")
        if resp.status_code == 200:
            return resp.json()
        return {"error": "Failed"}
    
    def run_demo(self):
        """Run complete demo"""
        print("="*60)
        print("  🚀 DYNAMIC PRICING AGENT - COMPLETE DEMO")
        print("="*60)
        
        # Health check
        print("\n📡 Checking API health...")
        if not self.check_health():
            print("❌ API is not running. Please start the backend first.")
            return
        print("✅ API is healthy!")
        
        # Get products
        print("\n📦 Fetching products...")
        products = self.get_products()
        print(f"✅ Found {len(products)} products")
        
        # Display products
        df = pd.DataFrame(products)
        print("\n📋 Product List:")
        print(df[['product_id', 'product_name', 'current_price', 'current_stock']].to_string(index=False))
        
        # Optimize individual products
        print("\n" + "="*60)
        print("  🎯 INDIVIDUAL OPTIMIZATION")
        print("="*60)
        
        for i, product in enumerate(products[:3], 1):
            print(f"\n--- Product {i}: {product['product_name']} ---")
            result = self.optimize_product(product['product_id'])
            
            if "error" not in result:
                print(f"  💰 Price: ${result['old_price']:.2f} → ${result['new_price']:.2f}")
                print(f"  🎯 Action: {result['action'].upper()}")
                print(f"  💡 Justification: {result['business_justification'][:100]}...")
                print(f"  📊 Confidence: {result['confidence_score']*100:.0f}%")
                self.results.append(result)
            else:
                print(f"  ❌ Error: {result['error']}")
            
            time.sleep(0.5)
        
        # Batch optimization
        print("\n" + "="*60)
        print("  ⚡ BATCH OPTIMIZATION")
        print("="*60)
        
        batch_result = self.batch_optimize()
        if "error" not in batch_result:
            print(f"✅ Optimized {batch_result['total_optimized']} products")
            decisions = pd.DataFrame(batch_result['decisions'])
            
            # Summary
            increases = len(decisions[decisions['action'] == 'increase'])
            decreases = len(decisions[decisions['action'] == 'decrease'])
            holds = len(decisions[decisions['action'] == 'hold'])
            
            print(f"\n📊 Summary:")
            print(f"  📈 Increases: {increases}")
            print(f"  📉 Decreases: {decreases}")
            print(f"  ➡️  Holds: {holds}")
            
            # Average change
            avg_change = (decisions['new_price'] - decisions['old_price']).mean()
            print(f"  💰 Avg Price Change: ${avg_change:.2f}")
            
            # Show top changes
            print(f"\n🏆 Top Changes:")
            top_increase = decisions.loc[decisions['new_price'].idxmax()]
            top_decrease = decisions.loc[decisions['new_price'].idxmin()]
            print(f"  📈 Largest Increase: {top_increase['product_name']} ${top_increase['old_price']:.2f} → ${top_increase['new_price']:.2f}")
            print(f"  📉 Largest Decrease: {top_decrease['product_name']} ${top_decrease['old_price']:.2f} → ${top_decrease['new_price']:.2f}")
            
            self.results.extend(batch_result['decisions'])
        else:
            print(f"❌ Error: {batch_result['error']}")
        
        # Save results
        print("\n" + "="*60)
        print("  💾 SAVING RESULTS")
        print("="*60)
        
        # Create reports directory
        os.makedirs("reports", exist_ok=True)
        
        # Save as JSON
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"reports/pricing_report_{timestamp}.json"
        
        report = {
            "timestamp": datetime.now().isoformat(),
            "total_products": len(products),
            "optimized_count": len(self.results),
            "results": self.results,
            "summary": {
                "increases": increases,
                "decreases": decreases,
                "holds": holds,
                "avg_price_change": float(avg_change)
            }
        }
        
        with open(filename, 'w') as f:
            json.dump(report, f, indent=2)
        
        print(f"✅ Report saved to: {filename}")
        
        # Print summary
        print("\n" + "="*60)
        print("  ✅ DEMO COMPLETE!")
        print("="*60)
        print(f"\n📊 Processed {len(self.results)} pricing decisions")
        print(f"📈 {increases} price increases recommended")
        print(f"📉 {decreases} price decreases recommended")
        print(f"📝 Report saved to reports/ directory")
        print("\n🌐 Open the dashboard: http://localhost:8501")
        print("="*60)

if __name__ == "__main__":
    demo = PricingAgentDemo()
    demo.run_demo()