import streamlit as st
import ccxt
import pandas as pd
import plotly.graph_objects as go
from datetime import datetime
import time

# 1. Sahifa sozlamalari
st.set_page_config(page_title="Order Flow Terminal", layout="wide")

# 2. Birja ulanishi
@st.cache_resource
def get_exchange():
    return ccxt.bybit({'enableRateLimit': True})

exchange = get_exchange()

# 3. Sidebar sozlamalari
st.sidebar.header("⚙️ Sozlamalar")
symbol = st.sidebar.text_input("Aktiv:", value="BTCUSDT")
timeframe = st.sidebar.selectbox("Vaqt oralig'i:", ['1m', '5m', '15m', '1h', '4h', '1d'])
min_volume = st.sidebar.number_input("Minimal lot ($):", value=5000)

# 4. Ma'lumotlarni olish
try:
    ohlcv = exchange.fetch_ohlcv(symbol, timeframe=timeframe, limit=100)
    df = pd.DataFrame(ohlcv, columns=['time', 'Open', 'High', 'Low', 'Close', 'Volume'])
    df['time'] = pd.to_datetime(df['time'], unit='ms')
    last_price = df['Close'].iloc[-1]
    
    # Taymer (sekundlar)
    seconds_left = 60 - datetime.now().second
    
    st.markdown(f"<h2 style='text-align: center;'>{symbol} | ${last_price:,.2f} <span style='color:gray; font-size:18px;'>{seconds_left}s</span></h2>", unsafe_allow_html=True)

    # --- GRAFIK ---
    fig = go.Figure(data=[go.Candlestick(
        x=df['time'], open=df['Open'], high=df['High'], low=df['Low'], close=df['Close'],
        increasing_line_color='#26a69a', decreasing_line_color='#ef5350'
    )])

    # Narx chizig'i
    fig.add_hline(y=last_price, line_dash="dot", line_color="#f2a900", 
                  annotation_text=f"{last_price} | {seconds_left}s", 
                  annotation_position="right")

    fig.update_layout(
        height=700, template="plotly_dark", dragmode='pan',
        margin=dict(l=10, r=60, t=20, b=10),
        paper_bgcolor='#131722', plot_bgcolor='#131722',
        xaxis_rangeslider_visible=False, hovermode="x unified"
    )
    
    fig.update_xaxes(showgrid=True, gridwidth=0.5, gridcolor='#2d2e32', tickformat='%H:%M')
    fig.update_yaxes(side="right", showgrid=True, gridwidth=0.5, gridcolor='#2d2e32', tickformat='.2f')

    # Dashboard qismlari
    col1, col2 = st.columns([3, 1])

    with col1:
        # MUHIM: Bu yerda endi sikl yo'q, shuning uchun xato chiqmaydi
        st.plotly_chart(fig, use_container_width=True, config={'scrollZoom': True, 'displayModeBar': False}, key="trading_chart")

    with col2:
        st.subheader("📊 Stakan")
        ob = exchange.fetch_order_book(symbol, limit=20)
        bid_vol = sum([b[1] for b in ob['bids']])
        ask_vol = sum([a[1] for a in ob['asks']])
        imbalance = (bid_vol / (bid_vol + ask_vol)) * 100
        st.progress(int(imbalance))
        
        st.divider()
        st.subheader("🐋 Yiriklar")
        trades = exchange.fetch_trades(symbol, limit=10)
        for t in trades:
            size = t['amount'] * t['price']
            if size >= min_volume:
                color = "#26a69a" if t['side'] == 'buy' else "#ef5350"
                st.markdown(f"<span style='color:{color}'>● ${size:,.0f}</span>", unsafe_allow_html=True)

    # 5. Avto-yangilanish (Xatosiz usul)
    time.sleep(1)
    st.rerun()

except Exception as e:
    st.error(f"Xato: {e}")
    time.sleep(5)
    st.rerun()