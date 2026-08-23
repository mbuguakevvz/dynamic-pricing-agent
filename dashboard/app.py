# dashboard/app.py
import streamlit as st
import requests
import pandas as pd
import plotly.express as px
from datetime import datetime
import time
import json

# Page configuration
st.set_page_config(
    page_title="Dynamic Pricing Agent",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better UI
st.markdown("""
    <style>
    .main-header {
        font-size: 2.5rem;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 1rem;
    }
    .justification-box {
        background-color: #f0f2f6;
        padding: 20px;
        border-radius: 10px;
        border-left: 5px solid #1f77b4;
        margin: 10px 0;
    }
    .metric-card {
        background-color: white;
        padding: 15px;
        border-radius: 8px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        text-align: center;
    }
    </style>
""", unsafe_allow_html=True)

# Header
st.markdown('<p class="main-header">🤖 Dynamic Pricing Command Center</p>', unsafe_allow_html=True)
st.markdown("---")

# Sidebar
st.sidebar.header("⚙️ Control Panel")
st.sidebar.markdown("---")


api_url = st.sidebar.text_input(
    "API Endpoint",
    value="http://127.0.0.1:8000",
    help="URL where your FastAPI backend is running"
)

# Refresh button
if st.sidebar.button("🔄 Refresh Data"):
    st.cache_data.clear()
    st.rerun()

st.sidebar.markdown("---")
st.sidebar.info("💡 **How it works:** The agent analyzes demand, competitor prices, and inventory to suggest optimal prices with full explanations.")

# Initialize session state
if 'last_result' not in st.session_state:
    st.session_state.last_result = None
if 'history_data' not in st.session_state:
    st.session_state.history_data = None

# Function to fetch products with caching
@st.cache_data(ttl=60)
def fetch_products(api_url):
    """Fetch all products from the API"""
    try:
        response = requests.get(f"{api_url}/products", timeout=5)
        if response.status_code == 200:
            return pd.DataFrame(response.json())
        else:
            st.error(f"API Error: {response.status_code}")
            return pd.DataFrame()
    except requests.exceptions.ConnectionError:
        st.error("❌ Cannot connect to API. Make sure the backend is running on port 8000")
        return pd.DataFrame()
    except Exception as e:
        st.error(f"❌ Error: {str(e)}")
        return pd.DataFrame()

# Fetch products
products_df = fetch_products(api_url)

# Check if we have data
if products_df.empty:
    st.warning("⚠️ No products found. Make sure the backend is running and has data.")
    st.stop()

# ---- MAIN DASHBOARD ----

# Top Metrics Row
col1, col2, col3, col4 = st.columns(4)

total_products = len(products_df)
in_stock = len(products_df[products_df['current_stock'] > 0])
avg_price = products_df['current_price'].mean() if 'current_price' in products_df.columns else 0
total_stock = products_df['current_stock'].sum() if 'current_stock' in products_df.columns else 0

with col1:
    st.metric("📦 Total Products", total_products)
with col2:
    st.metric("✅ In Stock", in_stock)
with col3:
    st.metric("💰 Avg Price", f"${avg_price:.2f}")
with col4:
    st.metric("📊 Total Inventory", f"{total_stock:,}")

st.markdown("---")

# ---- PRODUCT SELECTION ----

st.subheader("🎯 Product Optimization")
col_left, col_right = st.columns([2, 1])

with col_left:
    # Product selector with search
    product_options = products_df['product_id'].tolist()
    product_labels = [
        f"{row['product_id']} - {row['product_name']}" 
        for _, row in products_df.iterrows()
    ]
    
    selected_label = st.selectbox(
        "Select a product to optimize",
        options=product_labels,
        help="Choose a product to see pricing recommendations"
    )
    
    # Extract product ID from selection
    selected_product = selected_label.split(" - ")[0] if " - " in selected_label else selected_label

with col_right:
    st.write("")
    st.write("")
    optimize_button = st.button("🚀 Run Optimization", type="primary", use_container_width=True)

# ---- PRODUCT DETAILS ----

# Get current product data
current_product = products_df[products_df['product_id'] == selected_product]
if not current_product.empty:
    product_data = current_product.iloc[0]
    
    # Show product info
    st.subheader("📋 Product Details")
    info_col1, info_col2, info_col3, info_col4 = st.columns(4)
    
    with info_col1:
        st.info(f"**Category:** {product_data.get('category', 'N/A')}")
    with info_col2:
        st.info(f"**Cost Price:** ${product_data.get('cost_price', 0):.2f}")
    with info_col3:
        st.info(f"**Current Price:** ${product_data.get('current_price', 0):.2f}")
    with info_col4:
        stock_pct = (product_data['current_stock'] / (product_data.get('max_capacity', 100) or 100)) * 100
        st.info(f"**Stock Level:** {product_data['current_stock']} units ({stock_pct:.0f}%)")

# ---- RUN OPTIMIZATION ----

if optimize_button:
    with st.spinner("🧠 Agent is analyzing demand, competitors, and inventory..."):
        try:
            # Call the optimization API
            response = requests.post(
                f"{api_url}/optimize",
                json={"product_id": selected_product},
                timeout=10
            )
            
            if response.status_code == 200:
                result = response.json()
                st.session_state.last_result = result
                
                # ---- RESULTS DISPLAY ----
                st.markdown("---")
                st.subheader("📊 Optimization Results")
                
                # Price comparison
                res_col1, res_col2, res_col3 = st.columns(3)
                
                price_change = result['new_price'] - result['old_price']
                change_pct = (price_change / result['old_price']) * 100 if result['old_price'] > 0 else 0
                
                with res_col1:
                    st.metric(
                        "Current Price",
                        f"${result['old_price']:.2f}"
                    )
                
                with res_col2:
                    st.metric(
                        "Recommended Price",
                        f"${result['new_price']:.2f}",
                        delta=f"{price_change:+.2f} ({change_pct:+.1f}%)",
                        delta_color="normal"
                    )
                
                with res_col3:
                    action_color = "green" if result['action'] == "increase" else "red" if result['action'] == "decrease" else "orange"
                    st.metric(
                        "Action",
                        result['action'].upper(),
                        delta_color=action_color
                    )
                
                # Business Justification (The star feature)
                st.markdown("---")
                st.subheader("🧠 Business Justification")
                st.markdown(f"""
                    <div class="justification-box">
                        <p style="font-size: 1.1rem; margin: 0;">{result['business_justification']}</p>
                    </div>
                """, unsafe_allow_html=True)
                
                # Additional metrics
                st.markdown("---")
                st.subheader("📈 Decision Factors")
                
                metric_col1, metric_col2, metric_col3, metric_col4 = st.columns(4)
                
                with metric_col1:
                    st.metric(
                        "Demand Forecast",
                        f"{result['demand_forecast']:.1f} units/hr",
                        help="Predicted sales volume for the next 6 hours"
                    )
                
                with metric_col2:
                    st.metric(
                        "Competitor Avg",
                        f"${result['competitor_avg']:.2f}",
                        help="Average price across competitors"
                    )
                
                with metric_col3:
                    st.metric(
                        "Inventory Level",
                        f"{result['inventory_level']} units",
                        help="Current stock available"
                    )
                
                with metric_col4:
                    confidence_pct = result['confidence_score'] * 100
                    st.metric(
                        "Confidence Score",
                        f"{confidence_pct:.0f}%",
                        help="How confident the agent is in this recommendation"
                    )
                
                # Confidence gauge
                st.progress(result['confidence_score'], text="Confidence Level")
                
                # Raw decision data (for technical users)
                with st.expander("🔍 View Raw Decision Data"):
                    st.json(result)
                
                st.success("✅ Optimization complete! The agent has logged this decision for audit trail.")
                
            else:
                st.error(f"❌ Optimization failed: {response.text}")
                
        except requests.exceptions.ConnectionError:
            st.error("❌ Cannot connect to the API. Make sure the backend is running.")
        except Exception as e:
            st.error(f"❌ Error: {str(e)}")

# ---- PRICING HISTORY ----

st.markdown("---")
st.subheader("📜 Pricing History")

history_col1, history_col2 = st.columns([3, 1])

with history_col2:
    show_history = st.button("📊 Load History", use_container_width=True)
    history_limit = st.number_input("Limit", min_value=5, max_value=50, value=10)

if show_history:
    with st.spinner("Loading pricing history..."):
        try:
            response = requests.get(
                f"{api_url}/history/{selected_product}?limit={history_limit}",
                timeout=5
            )
            
            if response.status_code == 200:
                history_data = pd.DataFrame(response.json())
                st.session_state.history_data = history_data
                
                if not history_data.empty:
                    # Price trend chart
                    st.subheader("📈 Price Trend")
                    history_data['decision_timestamp'] = pd.to_datetime(history_data['decision_timestamp'])
                    history_data = history_data.sort_values('decision_timestamp')
                    
                    fig = px.line(
                        history_data,
                        x='decision_timestamp',
                        y=['old_price', 'new_price'],
                        title='Price Evolution Over Time',
                        labels={
                            'value': 'Price ($)',
                            'variable': 'Price Type',
                            'decision_timestamp': 'Timestamp'
                        },
                        markers=True
                    )
                    
                    fig.update_layout(
                        hovermode='x unified',
                        legend=dict(
                            yanchor="top",
                            y=0.99,
                            xanchor="left",
                            x=0.01
                        )
                    )
                    st.plotly_chart(fig, use_container_width=True)
                    
                    # History table
                    st.subheader("📋 Decision Log")
                    display_cols = ['decision_timestamp', 'old_price', 'new_price', 'justification', 'confidence_score']
                    
                    # Add confidence if available
                    if 'confidence_score' not in history_data.columns:
                        history_data['confidence_score'] = 'N/A'
                    
                    st.dataframe(
                        history_data[['decision_timestamp', 'old_price', 'new_price', 'justification']],
                        use_container_width=True,
                        height=300
                    )
                    
                    # Show stats
                    st.caption(f"Showing {len(history_data)} historical decisions")
                    
                else:
                    st.info("ℹ️ No historical data found for this product")
            else:
                st.error(f"Error loading history: {response.status_code}")
                
        except Exception as e:
            st.error(f"❌ Error loading history: {str(e)}")

# Show cached history if available
elif st.session_state.history_data is not None and not st.session_state.history_data.empty:
    st.info("ℹ️ Showing cached history. Click 'Load History' to refresh.")

# ---- BATCH OPTIMIZATION ----

st.markdown("---")
st.subheader("⚡ Batch Optimization")

batch_col1, batch_col2, batch_col3 = st.columns([1, 1, 1])

with batch_col1:
    batch_size = st.number_input("Products to optimize", min_value=1, max_value=20, value=5)

with batch_col2:
    run_batch = st.button("🚀 Run Batch Optimization", type="primary", use_container_width=True)

with batch_col3:
    st.write("")  # Placeholder

if run_batch:
    with st.spinner(f"Optimizing {batch_size} products..."):
        try:
            # Call batch endpoint
            response = requests.post(
                f"{api_url}/batch_optimize",
                timeout=30
            )
            
            if response.status_code == 200:
                batch_results = response.json()
                
                st.success(f"✅ Optimized {batch_results['total_optimized']} products")
                
                # Convert to DataFrame
                decisions_df = pd.DataFrame(batch_results['decisions'])
                
                # Summary metrics
                sum_col1, sum_col2, sum_col3 = st.columns(3)
                with sum_col1:
                    avg_price_change = (decisions_df['new_price'] - decisions_df['old_price']).mean()
                    st.metric("Avg Price Change", f"${avg_price_change:.2f}")
                with sum_col2:
                    increases = len(decisions_df[decisions_df['action'] == 'increase'])
                    st.metric("Price Increases", increases)
                with sum_col3:
                    decreases = len(decisions_df[decisions_df['action'] == 'decrease'])
                    st.metric("Price Decreases", decreases)
                
                # Batch results chart
                fig = px.bar(
                    decisions_df,
                    x='product_name',
                    y=['old_price', 'new_price'],
                    title='Price Changes Across Products',
                    barmode='group',
                    labels={'value': 'Price ($)', 'variable': 'Price Type'}
                )
                st.plotly_chart(fig, use_container_width=True)
                
                # Detailed results table
                with st.expander("📋 View Batch Results"):
                    st.dataframe(
                        decisions_df[['product_name', 'old_price', 'new_price', 'action', 'confidence_score']],
                        use_container_width=True
                    )
                
            else:
                st.error(f"❌ Batch optimization failed: {response.text}")
                
        except Exception as e:
            st.error(f"❌ Error: {str(e)}")

# ---- REAL-TIME SIMULATION ----

st.markdown("---")
st.subheader("🔄 Real-time Simulation")

sim_col1, sim_col2 = st.columns([2, 1])

with sim_col2:
    enable_simulation = st.checkbox("Enable auto-refresh", help="Automatically optimize this product every 10 seconds")
    simulation_interval = st.slider("Interval (seconds)", min_value=5, max_value=30, value=10)

if enable_simulation:
    sim_placeholder = st.empty()
    sim_status = st.empty()
    
    try:
        # Run simulation loop
        for i in range(10):  # Run 10 iterations
            with sim_status:
                st.info(f"🔄 Simulation iteration {i+1}/10")
            
            # Call optimization
            response = requests.post(
                f"{api_url}/optimize",
                json={"product_id": selected_product},
                timeout=5
            )
            
            if response.status_code == 200:
                result = response.json()
                
                # Display in placeholder
                with sim_placeholder.container():
                    sim_col1, sim_col2, sim_col3 = st.columns(3)
                    sim_col1.metric("Price", f"${result['new_price']:.2f}", 
                                   delta=f"${result['new_price'] - result['old_price']:.2f}")
                    sim_col2.metric("Action", result['action'].upper())
                    sim_col3.metric("Confidence", f"{result['confidence_score']*100:.0f}%")
                    
                    st.caption(f"🕐 {datetime.now().strftime('%H:%M:%S')} - {result['business_justification'][:100]}...")
            
            time.sleep(simulation_interval)
        
        sim_status.success("✅ Simulation complete!")
        
    except Exception as e:
        st.error(f"❌ Simulation error: {str(e)}")

# ---- FOOTER ----

st.markdown("---")
st.caption("🚀 Built with Streamlit | Dynamic Pricing Agent | Portfolio Project")
st.caption("📊 All decisions are logged for audit and explainability")

# Display connection status
st.sidebar.markdown("---")
st.sidebar.markdown("### 📡 Status")

try:
    health_check = requests.get(f"{api_url}/", timeout=2)
    if health_check.status_code == 200:
        st.sidebar.success("✅ Connected to API")
    else:
        st.sidebar.warning("⚠️ API not responding")
except:
    st.sidebar.error("❌ API offline")