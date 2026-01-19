import time
import random
import threading
from flask import Flask, render_template, jsonify, request

app = Flask(__name__)

# --- CONFIGURATION ---
TRANSACTION_FEE = 0.005 # 0.5% Fee

# --- ASSET CLASSES ---
class Asset:
    def __init__(self, id, name, type, volatility, base_price, color):
        self.id = id
        self.name = name
        self.type = type 
        self.balance = 0.0      
        self.invested = 0.0     
        self.price_multiplier = 1.0 
        self.volatility = volatility
        self.base_price = base_price # Simulated real-world price (e.g., BTC $90k)
        self.color = color # Chart color
        self.history = [1.0] * 40 # Store last 40 ticks for the graph

# Assets with realistic base prices and volatility
assets = {
    "btc":   Asset("btc", "Bitcoin", "crypto", 0.08, 95000.00, "#22d3ee"), # Cyan
    "eth":   Asset("eth", "Ethereum", "crypto", 0.07, 3400.00, "#a78bfa"),  # Purple
    "sol":   Asset("sol", "Solana", "crypto", 0.12, 145.00, "#34d399"),    # Green
    "sp500": Asset("sp500", "S&P 500", "stock", 0.015, 520.00, "#60a5fa"), # Blue
    "tsla":  Asset("tsla", "Tesla", "stock", 0.04, 210.00, "#f87171"),     # Red
    "nvda":  Asset("nvda", "NVIDIA", "stock", 0.05, 950.00, "#fbbf24"),    # Yellow
    "gold":  Asset("gold", "Gold", "commodity", 0.008, 2300.00, "#facc15") # Gold
}

recurring_bills = [
    {"id": 1, "name": "AWS Infrastructure", "amount": 145.50},
    {"id": 2, "name": "Adobe Creative Cloud", "amount": 59.99},
    {"id": 3, "name": "High-Speed Fiber", "amount": 89.00}
]

state = {
    "cash": 5000.0,
    "logs": [],
    "history_net_worth": [], 
    "history_labels": [],
    "sim_active": False,
    "tick": 0,
    "market_sentiment": 0.0 
}

# --- LOGGING ---
def log_tx(type_name, title, amount_str, color):
    entry = {
        "time": time.strftime("%H:%M:%S"),
        "type": type_name, 
        "title": title, 
        "amount": amount_str, 
        "color": color
    }
    state["logs"].insert(0, entry)
    if len(state["logs"]) > 60: state["logs"].pop()

# --- SIMULATION ENGINE ---
def simulation_loop():
    while True:
        if state["sim_active"]:
            state["tick"] += 1
            
            # 1. Market Sentiment
            sentiment_shift = random.uniform(-0.1, 0.1)
            state["market_sentiment"] = max(-1.0, min(1.0, state["market_sentiment"] + sentiment_shift))
            
            # 2. Update Assets
            for key, asset in assets.items():
                noise = random.uniform(-asset.volatility, asset.volatility)
                trend_impact = (state["market_sentiment"] * asset.volatility * 0.5)
                percent_change = noise + trend_impact
                
                # Update Price Multiplier
                asset.price_multiplier *= (1 + percent_change)
                
                # Update History (Keep last 40 points)
                asset.history.append(asset.price_multiplier)
                if len(asset.history) > 40: asset.history.pop(0)

            # 3. Random Income
            if random.random() < 0.15: 
                amount = random.randint(450, 1200)
                state["cash"] += amount
                log_tx("INCOME", "Client Invoice", f"+${amount}", "success")

            # 4. Auto-Pay Bills
            if random.random() < 0.05:
                bill = random.choice(recurring_bills)
                if state["cash"] >= bill["amount"]:
                    state["cash"] -= bill["amount"]
                    log_tx("AUTO-PAY", bill["name"], f"-${bill['amount']}", "gray")

            # 5. AI Rebalance
            total_portfolio_val = sum(a.balance * a.price_multiplier * a.base_price for a in assets.values())
            total_net_worth = state["cash"] + total_portfolio_val
            target_cash = total_net_worth * 0.20 
            
            if state["cash"] > target_cash + 1000:
                investable = state["cash"] - target_cash
                amount_per_asset = investable / 3
                # Simplified simulation logic
                for ticker in ['btc', 'sp500', 'nvda']:
                    # We track quantity now, not just dollar value
                    current_price = assets[ticker].base_price * assets[ticker].price_multiplier
                    qty_to_buy = amount_per_asset / current_price
                    
                    assets[ticker].invested += amount_per_asset
                    assets[ticker].balance += qty_to_buy
                
                state["cash"] -= investable
                log_tx("AI-AGENT", "Portfolio Rebalance", f"-${int(investable)}", "info")

            # 6. Global History
            state["history_net_worth"].append(round(total_net_worth, 2))
            state["history_labels"].append(time.strftime("%H:%M:%S"))
            if len(state["history_net_worth"]) > 30:
                state["history_net_worth"].pop(0)
                state["history_labels"].pop(0)

        time.sleep(1.0) 

thread = threading.Thread(target=simulation_loop, daemon=True)
thread.start()

# --- ROUTES ---

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/status')
def status():
    asset_data = []
    total_invested = 0
    total_current_value = 0
    
    for key, a in assets.items():
        current_price = a.base_price * a.price_multiplier
        position_value = a.balance * current_price
        
        pnl = position_value - a.invested
        pnl_percent = (pnl / a.invested * 100) if a.invested > 0 else 0
        
        # Calculate simulated history prices for the graph
        price_history = [p * a.base_price for p in a.history]
        
        asset_data.append({
            "id": key, 
            "name": a.name, 
            "type": a.type,
            "current_price": round(current_price, 2),
            "position_value": round(position_value, 2),
            "pnl": round(pnl, 2),
            "pnl_percent": round(pnl_percent, 2),
            "color": a.color,
            "history": price_history 
        })
        total_invested += a.invested
        total_current_value += position_value

    total_net_worth = state["cash"] + total_current_value
    total_pnl = total_current_value - total_invested
    
    return jsonify({
        "cash": round(state["cash"], 2),
        "net_worth": round(total_net_worth, 2),
        "total_pnl": round(total_pnl, 2),
        "market_sentiment": round(state["market_sentiment"], 2),
        "assets": asset_data,
        "logs": state["logs"],
        "bills": recurring_bills,
        "sim_active": state["sim_active"],
        "graph_data": state["history_net_worth"],
        "graph_labels": state["history_labels"]
    })

@app.route('/api/toggle_sim', methods=['POST'])
def toggle():
    state["sim_active"] = not state["sim_active"]
    return jsonify({"status": "ok", "active": state["sim_active"]})

@app.route('/api/add_bill', methods=['POST'])
def add_bill():
    data = request.json
    recurring_bills.append({"id": len(recurring_bills)+1, "name": data["name"], "amount": float(data["amount"])})
    return jsonify({"status": "success"})

@app.route('/api/manual_trade', methods=['POST'])
def manual_trade():
    data = request.json
    asset_id, action = data.get('asset'), data.get('action')
    try: amount = float(data.get('amount'))
    except: return jsonify({"status": "error", "msg": "Invalid Amount"}), 400

    if amount <= 0: return jsonify({"status": "error", "msg": "Positive amounts only"}), 400
    if asset_id not in assets: return jsonify({"status": "error", "msg": "Asset not found"}), 400

    asset = assets[asset_id]
    current_price = asset.base_price * asset.price_multiplier
    fee = amount * TRANSACTION_FEE

    if action == 'buy':
        total_cost = amount + fee
        if state['cash'] >= total_cost:
            state['cash'] -= total_cost
            qty = amount / current_price
            asset.invested += amount
            asset.balance += qty
            log_tx("TRADE-BUY", f"Long {asset.name}", f"-${amount}", "info")
            return jsonify({"status": "success", "msg": f"Bought {qty:.4f} {asset.name}"})
        else: return jsonify({"status": "error", "msg": "Insufficient Funds"}), 400

    elif action == 'sell':
        position_value = asset.balance * current_price
        if position_value >= amount:
            fraction = amount / position_value
            asset.balance -= asset.balance * fraction
            asset.invested -= asset.invested * fraction
            payout = amount - fee
            state['cash'] += payout
            log_tx("TRADE-SELL", f"Short {asset.name}", f"+${payout:.2f}", "warning")
            return jsonify({"status": "success", "msg": f"Sold ${amount} of {asset.name}"})
        else: return jsonify({"status": "error", "msg": "Insufficient Position"}), 400

@app.route('/api/withdraw', methods=['POST'])
def withdraw():
    try: amount = float(request.json.get('amount'))
    except: return jsonify({"status": "error", "msg": "Invalid Amount"}), 400
    if state['cash'] >= amount:
        state['cash'] -= amount
        log_tx("WITHDRAW", "Wire Transfer", f"-${amount}", "gray")
        return jsonify({"status": "success", "msg": "Wire Initiated"})
    else: return jsonify({"status": "error", "msg": "Insufficient Cash"}), 400

if __name__ == '__main__':
    app.run(debug=True, port=5000)