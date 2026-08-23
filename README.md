# 🤖 Dynamic Pricing Agent with Explainability

[![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.104+-green.svg)](https://fastapi.tiangolo.com)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.28+-red.svg)](https://streamlit.io)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

> **AI-powered dynamic pricing agent that analyzes demand, competitor pricing, and inventory levels to optimize prices in real-time with human-readable justifications.**

---

## 🎯 The Problem We Solve

Retailers and e-commerce businesses lose millions in revenue due to:
- **Static pricing** that doesn't adapt to market changes
- **Manual repricing** that can't keep up with competitors
- **Black-box AI** that makes decisions without explanation
- **Lost opportunities** from not capturing demand surges

Our agent solves these problems by continuously analyzing multiple factors and providing **explainable, actionable recommendations**.

---

## ✨ Key Features

### 🧠 Intelligent Decision Making
- **Demand Forecasting** - Predicts sales volume using ML
- **Competitor Analysis** - Tracks competitor pricing strategies
- **Inventory Optimization** - Balances stock levels with pricing
- **Real-time Adjustments** - Responds to market changes instantly

### 📊 Explainability (The Differentiator)
- **Human-readable justifications** for every decision
- **Confidence scores** for transparency
- **Audit trail** of all pricing decisions
- **Business-friendly explanations** (not just technical metrics)

### 🎛️ Interactive Dashboard
- **Visual command center** for monitoring
- **Batch optimization** for multiple products
- **Historical analysis** of pricing decisions
- **Real-time simulation** capabilities

---

## 🏗️ Architecture

---

## 🚀 Quick Start

### Prerequisites

- Python 3.8+
- Git

### Installation

```bash
# Clone the repository
git clone https://github.com/mbuguakevvz/dynamic-pricing-agent.git
cd dynamic-pricing-agent

# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Start the backend
python backend/main.py

# In another terminal, start the dashboard
streamlit run dashboard/app.py