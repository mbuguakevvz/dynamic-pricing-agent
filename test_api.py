# test_api.py
import requests
import json

try:
    print("Testing API connection...")
    response = requests.get("http://127.0.0.1:8000/")
    print(f"✅ API Status: {response.status_code}")
    print(f"✅ Response: {response.json()}")
    
    print("\nTesting products endpoint...")
    response = requests.get("http://127.0.0.1:8000/products")
    products = response.json()
    print(f"✅ Found {len(products)} products")
    if products:
        print(f"   First product: {products[0]['product_name']}")
    
    print("\nTesting optimization...")
    response = requests.post(
        "http://127.0.0.1:8000/optimize",
        json={"product_id": "SKU-1001"}
    )
    result = response.json()
    print(f"✅ Optimization successful!")
    print(f"   Product: {result['product_name']}")
    print(f"   Price: ${result['old_price']} -> ${result['new_price']}")
    print(f"   Action: {result['action']}")
    print(f"   Justification: {result['business_justification'][:50]}...")
    
except Exception as e:
    print(f"❌ Error: {e}")