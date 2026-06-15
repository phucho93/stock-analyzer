import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
from utils.data_fetcher import get_stock_info, get_price_history


def show(ticker: str):
    info = get_stock_info(ticker)
    price_df = get_price_history(ticker, period="1y")

    st.markdown(f"""
    <div class="main-header">
        <h1>📊 {ticker} — Tổng quan cổ phiếu</h1>
        <p>{info.get('longName', ticker)} · {info.get('exchange', '')} · {info.get('sector', '')} / {info.get('industry', '')}</p>
    </div>
    """, unsafe_allow_html=True)

    # Key metrics row
    price = info.get("regularMarketPrice") or info.get("currentPrice", 0)
    prev_close = info.get("regularMarketPreviousClose") or info.get("previousClose", price)
    pct_change = ((price - prev_close) / prev_close * 100) if prev_close else 0
    market_cap = info.get("marketCap", 0)
    pe = info.get("trailingPE", None)
    pb = info.get("priceToBook", None)
    div_yield = info.get("dividendYield", None)

    cols = st.columns(6)
    metrics = [
        ("Giá hiện tại", f"{price:,.0f}" if price else "N/A", f"{pct_change:+.2f}%", pct_change >= 0),
        ("Vốn hóa", f"{market_cap/1e9:.1f}B" if market_cap > 1e9 else f"{market_cap/1e6:.0f}M" if market_cap else "N/A", "", None),
        ("P/E (TTM)", f"{pe:.1f}x" if pe else "N/A", "", None),
        ("P/B", f"{pb:.2f}x" if pb else "N/A", "", None),
        ("Div Yield", f"{div_yield*100:.2f}%" if div_yield else "N/A", "", None),
        ("52W High", f"{info.get('fiftyTwoWeekHigh', 0):,.0f}" if info.get('fiftyTwoWeekHigh') else "N/A", "", None),
    ]

    for col, (label, val, change, pos) in zip(cols, metrics):
        with col:
            change_html = ""
            if change:
                cls = "metric-change-pos" if pos else "metric-change-neg"
                change_html = f'<div class="{cls}">{change}</div>'
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-value">{val}</div>
                <div class="metric-label">{label}</div>
                {change_html}
            </div>
            """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    col1, col2 = st.columns([2, 1])

    with col1:
        st.markdown("#### 📈 Biểu đồ giá 1 năm")
        if not price_df.empty:
            fig = go.Figure()
            fig.add_trace(go.Candlestick(
                x=price_df.index,
                open=price_df["Open"],
                high=price_df["High"],
                low=price_df["Low"],
                close=price_df["Close"],
                name="Price",
                increasing_line_color="#38a169",
                decreasing_line_color="#e53e3e",
            ))
            fig.add_trace(go.Scatter(
                x=price_df.index,
                y=price_df["Close"].rolling(20).mean(),
                name="MA20",
                line=dict(color="#3182ce", width=1.5),
            ))
            fig.add_trace(go.Scatter(
                x=price_df.index,
                y=price_df["Close"].rolling(50).mean(),
                name="MA50",
                line=dict(color="#d69e2e", width=1.5, dash="dot"),
            ))
            fig.update_layout(
                height=380,
                margin=dict(l=0, r=0, t=10, b=0),
                xaxis_rangeslider_visible=False,
                legend=dict(orientation="h", yanchor="bottom", y=1.02),
                plot_bgcolor="white",
                paper_bgcolor="white",
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Không tải được dữ liệu giá. Kiểm tra lại mã cổ phiếu.")

    with col2:
        st.markdown("#### 🏢 Thông tin doanh nghiệp")
        fields = {
            "Sàn giao dịch": info.get("exchange", "—"),
            "Ngành": info.get("sector", "—"),
            "Nhóm ngành": info.get("industry", "—"),
            "Số nhân viên": f"{info.get('fullTimeEmployees', 0):,}" if info.get('fullTimeEmployees') else "—",
            "Website": info.get("website", "—"),
            "Country": info.get("country", "—"),
            "Beta": f"{info.get('beta', 0):.2f}" if info.get('beta') else "—",
            "Float Shares": f"{info.get('floatShares', 0)/1e6:.1f}M" if info.get('floatShares') else "—",
        }
        for k, v in fields.items():
            st.markdown(f"**{k}:** {v}")

        # 52-week range bar
        lo = info.get("fiftyTwoWeekLow", 0)
        hi = info.get("fiftyTwoWeekHigh", 0)
        if lo and hi and price:
            st.markdown("---")
            st.markdown("**Range 52 tuần**")
            pct_pos = (price - lo) / (hi - lo) * 100 if hi > lo else 50
            st.progress(int(pct_pos))
            c1, c2, c3 = st.columns(3)
            c1.caption(f"Low\n{lo:,.0f}")
            c2.caption(f"Now\n{price:,.0f}")
            c3.caption(f"High\n{hi:,.0f}")

    # Business description
    desc = info.get("longBusinessSummary", "")
    if desc:
        st.markdown("---")
        st.markdown("#### 📝 Mô tả kinh doanh")
        with st.expander("Xem mô tả doanh nghiệp"):
            st.write(desc)

    # Volume chart
    if not price_df.empty and "Volume" in price_df.columns:
        st.markdown("#### 📊 Khối lượng giao dịch")
        fig_vol = px.bar(
            price_df.tail(60), x=price_df.tail(60).index, y="Volume",
            color_discrete_sequence=["#667eea"],
        )
        fig_vol.update_layout(
            height=150,
            margin=dict(l=0, r=0, t=5, b=0),
            xaxis_title="",
            yaxis_title="Volume",
            showlegend=False,
            plot_bgcolor="white",
            paper_bgcolor="white",
        )
        st.plotly_chart(fig_vol, use_container_width=True)
