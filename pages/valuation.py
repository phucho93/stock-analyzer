import streamlit as st
import plotly.graph_objects as go
import pandas as pd
import numpy as np
from utils.data_fetcher import get_stock_info, get_financials, calculate_ratios


def show(ticker: str):
    st.markdown(f"""
    <div class="main-header">
        <h1>🔮 {ticker} — Định giá (Valuation)</h1>
        <p>DCF Model · Comparable Multiples · Gordon Growth · Sensitivity Analysis</p>
    </div>
    """, unsafe_allow_html=True)

    info = get_stock_info(ticker)
    financials = get_financials(ticker)
    ratios = calculate_ratios(financials, info)

    current_price = info.get("regularMarketPrice") or info.get("currentPrice", 0)
    shares = info.get("sharesOutstanding", 1)

    tab1, tab2, tab3 = st.tabs([
        "📐 DCF Model",
        "📊 Comparable Multiples",
        "🎯 Tổng hợp định giá"
    ])

    # ─── TAB 1: DCF ───
    with tab1:
        st.markdown("### DCF Valuation — Free Cash Flow to Firm")

        # Get base FCF
        fcf_base = ratios.get("fcf")
        if fcf_base and fcf_base > 0:
            fcf_default = round(fcf_base / 1e9, 1)
        else:
            fcf_default = 100.0

        col_param, col_result = st.columns([1, 1])

        with col_param:
            st.markdown("**⚙️ Tham số DCF**")
            fcf = st.number_input("FCF năm gần nhất (tỷ VND / M USD)", value=fcf_default, step=10.0)
            g1 = st.slider("Tăng trưởng giai đoạn 1 (năm 1-5) %", min_value=-5.0, max_value=30.0, value=10.0, step=0.5)
            g2 = st.slider("Tăng trưởng giai đoạn 2 (năm 6-10) %", min_value=-5.0, max_value=20.0, value=6.0, step=0.5)
            g_terminal = st.slider("Terminal growth rate %", min_value=0.0, max_value=5.0, value=3.0, step=0.25)
            wacc = st.slider("WACC %", min_value=5.0, max_value=25.0, value=12.0, step=0.25)
            net_debt = st.number_input("Net Debt (tỷ / M, âm = net cash)", value=0.0, step=10.0)

        with col_result:
            # Calculate DCF
            fcf_vals = []
            cf = fcf
            for yr in range(1, 11):
                g = g1 / 100 if yr <= 5 else g2 / 100
                cf = cf * (1 + g)
                fcf_vals.append(cf)

            discount_factors = [(1 / (1 + wacc / 100) ** yr) for yr in range(1, 11)]
            pv_fcfs = [f * d for f, d in zip(fcf_vals, discount_factors)]

            terminal_fcf = fcf_vals[-1] * (1 + g_terminal / 100)
            terminal_value = terminal_fcf / (wacc / 100 - g_terminal / 100)
            pv_terminal = terminal_value * discount_factors[-1]

            total_pv = sum(pv_fcfs) + pv_terminal
            equity_value = total_pv - net_debt

            price_target = equity_value / (shares / 1e9) if shares > 1e6 else equity_value
            upside = ((price_target - current_price) / current_price * 100) if current_price else 0

            st.markdown("**📊 Kết quả DCF**")

            m1, m2 = st.columns(2)
            m1.metric("Tổng PV (FCF)", f"{sum(pv_fcfs):.1f}")
            m2.metric("PV Terminal Value", f"{pv_terminal:.1f}")

            m3, m4 = st.columns(2)
            m3.metric("Equity Value", f"{equity_value:.1f}")
            m4.metric("Giá mục tiêu", f"{price_target:.0f}", f"{upside:+.1f}%")

            if upside > 20:
                st.success(f"🟢 **UPSIDE {upside:.1f}%** — DCF cho thấy cổ phiếu ĐANG UNDERVALUE")
            elif upside > -10:
                st.info(f"🔵 **{upside:.1f}%** — Cổ phiếu định giá hợp lý")
            else:
                st.error(f"🔴 **DOWNSIDE {upside:.1f}%** — Có thể OVERVALUE theo DCF")

            # Terminal value composition
            tv_pct = pv_terminal / total_pv * 100 if total_pv else 0
            st.markdown(f"_Terminal Value chiếm {tv_pct:.0f}% tổng giá trị (bình thường: 60–80%)_")

        # DCF Waterfall
        st.markdown("---")
        st.markdown("#### 📊 DCF Cash Flow Profile")
        years = [f"Y{i}" for i in range(1, 11)] + ["Terminal"]
        vals = pv_fcfs + [pv_terminal]
        fig_dcf = go.Figure()
        fig_dcf.add_trace(go.Bar(
            x=years, y=pv_fcfs + [0],
            name="PV FCF",
            marker_color="#48bb78",
        ))
        fig_dcf.add_trace(go.Bar(
            x=years, y=[0] * 10 + [pv_terminal],
            name="PV Terminal Value",
            marker_color="#667eea",
        ))
        fig_dcf.update_layout(
            height=280, barmode="overlay",
            margin=dict(l=0, r=0, t=20, b=0),
            legend=dict(orientation="h"),
            plot_bgcolor="white", paper_bgcolor="white",
        )
        st.plotly_chart(fig_dcf, use_container_width=True)

        # Sensitivity table
        st.markdown("#### 🔄 Sensitivity Analysis — WACC vs Terminal Growth")
        wacc_range = [wacc - 2, wacc - 1, wacc, wacc + 1, wacc + 2]
        g_term_range = [g_terminal - 1, g_terminal - 0.5, g_terminal, g_terminal + 0.5, g_terminal + 1]
        g_term_range = [max(0, g) for g in g_term_range]

        sens_data = {}
        for gt in g_term_range:
            row = {}
            for wc in wacc_range:
                tv_sens = fcf_vals[-1] * (1 + gt / 100) / (wc / 100 - gt / 100) if wc > gt else None
                if tv_sens:
                    pv_tv_sens = tv_sens / (1 + wc / 100) ** 10
                    total_sens = sum([f / (1 + wc / 100) ** (i + 1) for i, f in enumerate(fcf_vals)]) + pv_tv_sens
                    price_sens = (total_sens - net_debt) / (shares / 1e9) if shares > 1e6 else (total_sens - net_debt)
                    row[f"WACC={wc:.1f}%"] = round(price_sens, 0)
                else:
                    row[f"WACC={wc:.1f}%"] = "N/A"
            sens_data[f"g={gt:.1f}%"] = row

        df_sens = pd.DataFrame(sens_data).T

        def color_updown(val):
            if not isinstance(val, (int, float)):
                return ""
            if current_price and val > current_price * 1.15:
                return "background-color: #c6f6d5; color: #22543d"
            elif current_price and val < current_price * 0.85:
                return "background-color: #fed7d7; color: #742a2a"
            return "background-color: #fef3c7; color: #744210"

        st.dataframe(df_sens.style.applymap(color_updown), use_container_width=True)
        if current_price:
            st.caption(f"🟢 > giá hiện tại {current_price:,.0f}×1.15  |  🟡 trong range  |  🔴 < giá hiện tại×0.85")

    # ─── TAB 2: Comps ───
    with tab2:
        st.markdown("### Comparable Company Analysis")
        st.markdown("Nhập dữ liệu peer companies để so sánh bội số định giá")

        # Manual peer input
        with st.expander("➕ Nhập dữ liệu Peer Companies", expanded=True):
            st.caption("Nhập thông tin các công ty cùng ngành để so sánh")
            peer_data = st.data_editor(
                pd.DataFrame({
                    "Ticker": [ticker, "", "", "", ""],
                    "P/E": [ratios.get("trailingPE", 0), 0, 0, 0, 0],
                    "P/B": [ratios.get("priceToBook", 0), 0, 0, 0, 0],
                    "EV/EBITDA": [ratios.get("enterpriseToEbitda", 0), 0, 0, 0, 0],
                    "ROE (%)": [ratios.get("roe", 0), 0, 0, 0, 0],
                    "Net Margin (%)": [ratios.get("net_margin", 0), 0, 0, 0, 0],
                    "Ghi chú": [ticker, "Peer 2", "Peer 3", "Peer 4", "Peer 5"],
                }),
                num_rows="dynamic",
                use_container_width=True,
                key="peer_table"
            )

        # Filter non-empty rows
        peer_clean = peer_data[peer_data["Ticker"].str.strip() != ""].copy()
        if len(peer_clean) > 1:
            # Peer average multiples
            numeric_cols = ["P/E", "P/B", "EV/EBITDA", "ROE (%)", "Net Margin (%)"]
            peer_numeric = peer_clean[numeric_cols].replace(0, np.nan)
            peer_avg = peer_numeric.mean()

            st.markdown("---")
            st.markdown("#### 📊 So sánh Bội số Định giá")

            fig_bar = go.Figure()
            for col in ["P/E", "P/B", "EV/EBITDA"]:
                vals = peer_clean[col].replace(0, np.nan).tolist()
                fig_bar.add_trace(go.Bar(
                    name=col,
                    x=peer_clean["Ticker"].tolist(),
                    y=vals,
                    text=[f"{v:.1f}x" if v else "" for v in vals],
                    textposition="outside",
                ))
            fig_bar.update_layout(
                barmode="group", height=320,
                margin=dict(l=0, r=0, t=20, b=0),
                legend=dict(orientation="h"),
                plot_bgcolor="white", paper_bgcolor="white",
            )
            st.plotly_chart(fig_bar, use_container_width=True)

            # Implied prices from peer multiples
            st.markdown("#### 🎯 Giá Implied từ Peer Multiples")
            ebitda = ratios.get("_ebitda")
            ni = ratios.get("_net_income")
            equity = ratios.get("_total_equity")
            market_cap = info.get("marketCap", 0)

            implied = {}
            if ni and shares and peer_avg.get("P/E") and peer_avg["P/E"] > 0:
                pe_implied = peer_avg["P/E"] * ni / (shares if shares > 1 else 1)
                implied["P/E (peer avg)"] = pe_implied

            col_imp = st.columns(len(implied) + 1)
            col_imp[0].metric("Giá hiện tại", f"{current_price:,.0f}" if current_price else "N/A")
            for i, (method, price_impl) in enumerate(implied.items()):
                upside_impl = ((price_impl - current_price) / current_price * 100) if current_price else 0
                col_imp[i + 1].metric(method, f"{price_impl:,.0f}", f"{upside_impl:+.1f}%")

    # ─── TAB 3: Summary ───
    with tab3:
        st.markdown("### 🎯 Tổng hợp định giá — Bull / Base / Bear")

        c1, c2, c3 = st.columns(3)
        with c1:
            bull_target = st.number_input("🟢 Bull Case Target Price", value=round(price_target * 1.25, 0) if 'price_target' in dir() else 0, step=100.0)
            bull_thesis = st.text_area("Luận điểm Bull:", height=100, placeholder="VD: Tăng trưởng mạnh, margin mở rộng...")
        with c2:
            base_target = st.number_input("🔵 Base Case Target Price", value=round(price_target, 0) if 'price_target' in dir() else 0, step=100.0)
            base_thesis = st.text_area("Luận điểm Base:", height=100, placeholder="VD: Tăng trưởng theo ngành, duy trì margin...")
        with c3:
            bear_target = st.number_input("🔴 Bear Case Target Price", value=round(price_target * 0.75, 0) if 'price_target' in dir() else 0, step=100.0)
            bear_thesis = st.text_area("Luận điểm Bear:", height=100, placeholder="VD: Cạnh tranh tăng, lãi suất cao...")

        if current_price and any([bull_target, base_target, bear_target]):
            fig_range = go.Figure()
            cases = ["Bear", "Base", "Bull"]
            targets = [bear_target, base_target, bull_target]
            colors = ["#e53e3e", "#3182ce", "#38a169"]

            for case, target, color in zip(cases, targets, colors):
                if target:
                    upside_case = (target - current_price) / current_price * 100
                    fig_range.add_trace(go.Scatter(
                        x=[case], y=[target],
                        mode="markers+text",
                        marker=dict(size=20, color=color),
                        text=[f"{target:,.0f}\n({upside_case:+.0f}%)"],
                        textposition="top center",
                        name=f"{case}: {target:,.0f}",
                    ))

            fig_range.add_hline(y=current_price, line_dash="dash", line_color="gray",
                                annotation_text=f"Giá hiện tại: {current_price:,.0f}")
            fig_range.update_layout(
                title="Kịch bản định giá so với giá hiện tại",
                height=320,
                margin=dict(l=0, r=0, t=40, b=0),
                plot_bgcolor="white", paper_bgcolor="white",
                showlegend=True,
            )
            st.plotly_chart(fig_range, use_container_width=True)
