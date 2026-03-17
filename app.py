import streamlit as st
import pandas as pd
import numpy as np
import time

# --- INITIALIZATION ---
if 'sol_balance' not in st.session_state:
    st.session_state.sol_balance = 100.0
if 'token_balance' not in st.session_state:
    st.session_state.token_balance = 0.0
if 'trades' not in st.session_state:
    st.session_state.trades = []

# Pump.fun Constants
V_SOL_START = 30
V_TOKEN_START = 1073000000
K = V_SOL_START * V_TOKEN_START
GRADUATION_SOL = 85

st.set_page_config(page_title="Pump.fun Simulator", layout="wide")

# --- SIDEBAR: WALLET MANAGEMENT ---
with st.sidebar:
    st.header("💳 Test Wallet")
    
    # FIX: We use a temporary key for the input and manually update the state
    # This avoids the "StreamlitAPIException"
    new_sol = st.number_input("Edit SOL Balance", value=float(st.session_state.sol_balance), step=1.0)
    st.session_state.sol_balance = new_sol
    
    new_tokens = st.number_input("Edit Token Balance", value=float(st.session_state.token_balance), step=100000.0)
    st.session_state.token_balance = new_tokens
    
    st.divider()
    
    # Portfolio Math
    net_sol_in_curve = sum([t['sol_change'] for t in st.session_state.trades])
    current_v_sol = V_SOL_START + net_sol_in_curve
    current_v_tokens = K / current_v_sol
    current_price = current_v_sol / current_v_tokens
    
    st.metric("Estimated Portfolio (SOL)", f"{(st.session_state.sol_balance + (st.session_state.token_balance * current_price)):.4f}")
    
    if st.button("Reset All Data", type="primary", use_container_width=True):
        st.session_state.sol_balance = 100.0
        st.session_state.token_balance = 0.0
        st.session_state.trades = []
        st.rerun()

# --- MAIN INTERFACE ---
st.title("🚀 Pump.fun Bonding Curve Tester")

col_trade, col_viz = st.columns([1, 1.5])

with col_trade:
    st.subheader("Execute Trade")
    # Trade amount cannot exceed current wallet
    max_trade = max(0.0, st.session_state.sol_balance)
    trade_amount = st.number_input("Trade Amount (SOL)", min_value=0.0, max_value=max_trade, value=min(1.0, max_trade), step=0.1)
    
    # BUY BUTTON
    if st.button("🟢 Buy Tokens", use_container_width=True):
        if st.session_state.sol_balance >= trade_amount and trade_amount > 0:
            new_v_sol = current_v_sol + trade_amount
            new_v_tokens = K / new_v_sol
            tokens_received = current_v_tokens - new_v_tokens
            
            # UPDATE STATE
            st.session_state.sol_balance -= trade_amount
            st.session_state.token_balance += tokens_received
            st.session_state.trades.append({
                "Time": time.strftime("%H:%M:%S"),
                "Type": "BUY",
                "SOL": f"-{trade_amount:.2f}",
                "Tokens": f"+{tokens_received:,.0f}",
                "sol_change": trade_amount 
            })
            st.rerun()
    
    # SELL BUTTON
    sell_percent = st.slider("Sell % of Holdings", 0, 100, 100)
    if st.button("🔴 Sell Tokens", use_container_width=True):
        tokens_to_sell = st.session_state.token_balance * (sell_percent / 100)
        if tokens_to_sell > 0:
            new_v_tokens = current_v_tokens + tokens_to_sell
            new_v_sol = K / new_v_tokens
            sol_received = current_v_sol - new_v_sol
            
            # UPDATE STATE
            st.session_state.sol_balance += sol_received
            st.session_state.token_balance -= tokens_to_sell
            st.session_state.trades.append({
                "Time": time.strftime("%H:%M:%S"),
                "Type": "SELL",
                "SOL": f"+{sol_received:.4f}",
                "Tokens": f"-{tokens_to_sell:,.0f}",
                "sol_change": -sol_received
            })
            st.rerun()

with col_viz:
    st.subheader("Curve Progress")
    progress_val = min((current_v_sol - 30) / (85 - 30), 1.0)
    st.progress(progress_val, text=f"{progress_val*100:.1f}% to Graduation ({current_v_sol:.2f}/85 SOL)")
    
    # Chart
    steps = np.linspace(30, 85, 100)
    prices = [s / (K / s) for s in steps]
    chart_data = pd.DataFrame({"SOL Reserve": steps, "Token Price": prices})
    st.line_chart(chart_data, x="SOL Reserve", y="Token Price")

st.divider()
st.subheader("📜 Transaction Ledger")
if st.session_state.trades:
    display_df = pd.DataFrame(st.session_state.trades).drop(columns=['sol_change'])
    st.dataframe(display_df, use_container_width=True)
else:
    st.info("No trades yet.")