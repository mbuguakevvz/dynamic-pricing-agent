# dashboard/advanced_app.py - Premium Dashboard
import streamlit as st
import requests
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import time
import numpy as np

# Page config
st.set_page_config(
    page_title="Dynamic Pricing Agent Pro",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for professional look
st.markdown("""
    <style>
        .main-header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            padding: 20px;
            border-radius: 10px;
            color: white !important;
            text-align: center;
            margin-bottom: 30px;
        }
        .metric-card {
            background: white;
            padding: 15px;
            border-radius: 10px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }
        .justification-box {
            background: #f8f9fa;
            border-left: 4px solid #667eea;
            padding: 20px;
            border-radius: 5px;
            margin: 10px 0;
        }
        .stMetric {
            background: white;
            padding: 10px;
            border-radius: 10px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.05);
        }
    </style>
""", unsafe_allow_html=True)

# Header
st.markdown("""
    <div class="main-header">
        <h1>🚀 Dynamic Pricing Agent Pro</h1>
        <p>AI-Powered Price Optimization with Explainability</p>
    </div>
""", unsafe_allow_html=True)

# Sidebar
with st.sidebar:
    st.markdown("### ⚙️ Control Center")
    
    api_url = st.text_input("API Endpoint", "http://127.0.0.1:8000")
    
    # Connection status
    try:
        resp = requests.get(f"{api_url}/", timeout=2)
        if resp.status_code == 200:
            st.success("✅ Connected to API")
        else:
            st.warning("⚠️ API not responding")
    except:
        st.error("❌ API offline")
    
    st.markdown("---")
    
    # Filters
    st.markdown("### 🔍 Filters")
    category_filter = st.multiselect(
        "Category",
        options=["All", "Electronics", "Wearables", "Accessories", "Computer", "Audio", "Home", "Kitchen", "Fitness"],
        default=["All"]
    )
    
    stock_filter = st.slider("Min Stock Level", 0, 500, 0)
    
    st.markdown("---")
    st.info("💡 **How it works:** The agent analyzes demand, competitors, and inventory to optimize pricing with full explanations.")

# Fetch products
@st.cache_data(ttl=30)
def fetch_products():
    try:
        resp = requests.get(f"{api_url}/products", timeout=5)
        if resp.status_code == 200:
            return pd.DataFrame(resp.json())
        return pd.DataFrame()
    except:
        return pd.DataFrame()

products_df = fetch_products()

if products_df.empty:
    st.warning("No products found. Make sure the backend is running.")
    st.stop()

# Filter products
if "All" not in category_filter:
    products_df = products_df[products_df['category'].isin(category_filter)]
products_df = products_df[products_df['current_stock'] >= stock_filter]

# Dashboard metrics
st.markdown("### 📊 Key Performance Indicators")

col1, col2, col3, col4, col5 = st.columns(5)

with col1:
    st.metric("Total Products", len(products_df))
with col2:
    total_stock = products_df['current_stock'].sum()
    st.metric("Total Inventory", f"{total_stock:,}")
with col3:
    avg_price = products_df['current_price'].mean()
    st.metric("Avg Price", f"${avg_price:.2f}")
with col4:
    total_value = (products_df['current_price'] * products_df['current_stock']).sum()
    st.metric("Inventory Value", f"${total_value:,.0f}")
with col5:
    low_stock = len(products_df[products_df['current_stock'] < 50])
    st.metric("Low Stock Items", low_stock, delta=f"{low_stock} items")

st.markdown("---")

# Main dashboard
tab1, tab2, tab3, tab4 = st.tabs(["🎯 Optimize", "📈 Analytics", "📜 History", "⚡ Batch"])

# Tab 1: Optimize
with tab1:
    col_left, col_right = st.columns([2, 1])
    
    with col_left:
        selected_product = st.selectbox(
            "Select Product",
            options=products_df['product_id'].tolist(),
            format_func=lambda x: f"{x} - {products_df[products_df['product_id']==x]['product_name'].iloc[0]}"
        )
    
    with col_right:
        st.write("")
        optimize_btn = st.button("🚀 Run Optimization", type="primary", use_container_width=True)
    
    if optimize_btn:
        with st.spinner("🧠 Agent analyzing market conditions..."):
            try:
                resp = requests.post(
                    f"{api_url}/optimize",
                    json={"product_id": selected_product},
                    timeout=10
                )
                
                if resp.status_code == 200:
                    result = resp.json()
                    
                    if "error" in result:
                        st.error(result["error"])
                    else:
                        # Display results
                        st.markdown("---")
                        st.markdown("### 📊 Optimization Results")
                        
                        # Price cards
                        price_col1, price_col2, price_col3 = st.columns(3)
                        
                        with price_col1:
                            st.metric(
                                "Current Price",
                                f"${result['old_price']:.2f}",
                                delta="Current"
                            )
                        
                        with price_col2:
                            change = result['new_price'] - result['old_price']
                            st.metric(
                                "Recommended Price",
                                f"${result['new_price']:.2f}",
                                delta=f"{change:+.2f} ({change/result['old_price']*100:+.1f}%)"
                            )
                        
                        with price_col3:
                            actions = {
                                'increase': '📈 Increase',
                                'decrease': '📉 Decrease',
                                'hold': '➡️ Hold'
                            }
                            st.metric(
                                "Action",
                                actions.get(result['action'], result['action']),
                                delta_color="normal"
                            )
                        
                        # Business justification (Star feature)
                        st.markdown("---")
                        st.markdown("### 🧠 Business Justification")
                        st.markdown(f"""
                            <div class="justification-box">
                                <strong>Why this price?</strong><br>
                                {result['business_justification']}
                            </div>
                        """, unsafe_allow_html=True)
                        
                        # Decision factors
                        st.markdown("---")
                        st.markdown("### 📈 Decision Factors")
                        
                        f_col1, f_col2, f_col3, f_col4 = st.columns(4)
                        
                        with f_col1:
                            st.metric("Demand Forecast", f"{result['demand_forecast']:.1f} units/hr")
                        with f_col2:
                            st.metric("Competitor Avg", f"${result['competitor_avg']:.2f}")
                        with f_col3:
                            st.metric("Inventory Level", f"{result['inventory_level']} units")
                        with f_col4:
                            confidence = result['confidence_score'] * 100
                            st.metric("Confidence", f"{confidence:.0f}%")
                        
                        # Confidence bar
                        st.progress(result['confidence_score'], text="Confidence Level")
                        
                        # Save to session state
                        st.session_state['last_result'] = result
                        
                else:
                    st.error(f"Error: {resp.status_code}")
                    
            except Exception as e:
                st.error(f"Connection error: {e}")
    
    # Show last result if exists
    if 'last_result' in st.session_state and not optimize_btn:
        result = st.session_state['last_result']
        st.markdown("---")
        st.markdown("### 📋 Last Optimization")
        
        col1, col2, col3 = st.columns(3)
        col1.metric("Product", result['product_name'])
        col2.metric("Price", f"${result['new_price']:.2f}", delta=f"${result['new_price'] - result['old_price']:.2f}")
        col3.metric("Action", result['action'].upper())

# Tab 2: Analytics
with tab2:
    st.markdown("### 📈 Inventory Analytics")
    
    # Inventory distribution
    fig1 = px.histogram(
        products_df,
        x='current_stock',
        color='category',
        title='Inventory Distribution by Category',
        labels={'current_stock': 'Stock Level', 'count': 'Number of Products'},
        nbins=20
    )
    st.plotly_chart(fig1, use_container_width=True)
    
    # Price vs Stock scatter
    fig2 = px.scatter(
        products_df,
        x='current_stock',
        y='current_price',
        color='category',
        size='cost_price',
        title='Price vs Inventory Analysis',
        labels={'current_stock': 'Stock Level', 'current_price': 'Price ($)'},
        hover_data=['product_name']
    )
    st.plotly_chart(fig2, use_container_width=True)
    
    # Category breakdown
    col1, col2 = st.columns(2)
    
    with col1:
        category_summary = products_df.groupby('category').agg({
            'product_id': 'count',
            'current_stock': 'sum'
        }).reset_index()
        category_summary.columns = ['Category', 'Count', 'Total Stock']
        
        fig3 = px.pie(
            category_summary,
            values='Count',
            names='Category',
            title='Products by Category'
        )
        st.plotly_chart(fig3, use_container_width=True)
    
    with col2:
        fig4 = px.bar(
            category_summary,
            x='Category',
            y='Total Stock',
            title='Total Stock by Category',
            color='Category'
        )
        st.plotly_chart(fig4, use_container_width=True)

# Tab 3: History
with tab3:
    st.markdown("### 📜 Pricing Decision History")
    
    if 'last_result' in st.session_state:
        product_id = st.session_state['last_result']['product_id']
    else:
        product_id = products_df['product_id'].iloc[0]
    
    col1, col2 = st.columns([2, 1])
    
    with col2:
        history_limit = st.slider("Number of records", 5, 50, 10)
        load_history = st.button("📊 Load History", use_container_width=True)
    
    if load_history:
        try:
            resp = requests.get(f"{api_url}/history/{product_id}?limit={history_limit}", timeout=5)
            
            if resp.status_code == 200:
                history = pd.DataFrame(resp.json())
                
                if not history.empty:
                    history['decision_timestamp'] = pd.to_datetime(history['decision_timestamp'])
                    
                    # Price trend
                    fig = px.line(
                        history,
                        x='decision_timestamp',
                        y=['old_price', 'new_price'],
                        title=f'Price History - {product_id}',
                        labels={'value': 'Price ($)', 'decision_timestamp': 'Date'},
                        markers=True
                    )
                    st.plotly_chart(fig, use_container_width=True)
                    
                    # Table
                    st.dataframe(
                        history[['decision_timestamp', 'old_price', 'new_price', 'justification']],
                        use_container_width=True,
                        height=300
                    )
                else:
                    st.info("No history available")
                    
        except Exception as e:
            st.error(f"Error loading history: {e}")
    else:
        st.info("Click 'Load History' to view pricing decisions")

# Tab 4: Batch
with tab4:
    st.markdown("### ⚡ Batch Optimization")
    
    col1, col2, col3 = st.columns([1, 1, 1])
    
    with col2:
        batch_btn = st.button("🚀 Optimize All Products", type="primary", use_container_width=True)
    
    if batch_btn:
        with st.spinner("🧠 Optimizing all products..."):
            try:
                resp = requests.post(f"{api_url}/batch_optimize", timeout=30)
                
                if resp.status_code == 200:
                    data = resp.json()
                    
                    if "error" in data:
                        st.error(data["error"])
                    else:
                        decisions = pd.DataFrame(data['decisions'])
                        
                        # Summary
                        st.success(f"✅ Optimized {len(decisions)} products")
                        
                        # Summary metrics
                        c1, c2, c3, c4 = st.columns(4)
                        with c1:
                            st.metric("Total Products", len(decisions))
                        with c2:
                            avg_change = (decisions['new_price'] - decisions['old_price']).mean()
                            st.metric("Avg Price Change", f"${avg_change:.2f}")
                        with c3:
                            increases = len(decisions[decisions['action'] == 'increase'])
                            st.metric("Increases", increases)
                        with c4:
                            decreases = len(decisions[decisions['action'] == 'decrease'])
                            st.metric("Decreases", decreases)
                        
                        # Visualization
                        fig = px.bar(
                            decisions,
                            x='product_name',
                            y=['old_price', 'new_price'],
                            title='Price Optimization Results',
                            barmode='group',
                            labels={'value': 'Price ($)', 'variable': 'Price Type'}
                        )
                        st.plotly_chart(fig, use_container_width=True)
                        
                        # Detailed table
                        with st.expander("📋 Detailed Results"):
                            st.dataframe(decisions, use_container_width=True)
                        
                else:
                    st.error(f"Error: {resp.status_code}")
                    
            except Exception as e:
                st.error(f"Error: {e}")

# Footer
st.markdown("---")
st.caption("🚀 Built with ❤️ | Dynamic Pricing Agent Pro | All decisions logged for audit")

# Auto-refresh
if st.sidebar.checkbox("🔄 Enable auto-refresh", value=False):
    st.sidebar.info(f"Auto-refreshing every 30 seconds...")
    time.sleep(30)
    st.rerun()