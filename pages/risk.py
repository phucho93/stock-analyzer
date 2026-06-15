import streamlit as st
import plotly.graph_objects as go
import pandas as pd
import numpy as np
from utils.data_fetcher import get_stock_info, get_financials, calculate_ratios, get_price_history


def show(ticker: str):
    st.markdown(f"""
    <div class="main-header">
        <h1>⚠️ {ticker} — Phân tích Rủi ro</h1>
        <p>Risk Matrix · Volatility · Stress Test · Monte Carlo Price Simulation</p>
    </div>
    """, unsafe_allow_html=True)

    info = get_stock_info(ticker)
    financials = get_financials(ticker)
    ratios = calculate_ratios(financials, info)
    price_df = get_price_history(ticker, period="2y")

    tab1, tab2, tab3 = st.tabs([
        "🗺️ Risk Matrix",
        "📉 Volatility & VaR",
        "🎲 Monte Carlo Simulation"
    ])

    # ─── TAB 1: Risk Matrix ───
    with tab1:
        st.markdown("### Risk Assessment Matrix")

        risks = []

        # Financial risks
        debt_ebitda = ratios.get("debt_ebitda")
        if debt_ebitda:
            impact = "High" if debt_ebitda > 3 else ("Medium" if debt_ebitda > 2 else "Low")
            risks.append({"Category": "Tài chính", "Rủi ro": "Đòn bẩy tài chính cao",
                          "Impact": impact, "Likelihood": "Medium",
                          "Mô tả": f"Debt/EBITDA = {debt_ebitda:.1f}x",
                          "Biện pháp": "Theo dõi dòng tiền & lịch trả nợ"})

        ic = ratios.get("interest_coverage")
        if ic and ic < 5:
            risks.append({"Category": "Tài chính", "Rủi ro": "Rủi ro lãi suất",
                          "Impact": "High" if ic < 2 else "Medium", "Likelihood": "Medium",
                          "Mô tả": f"Interest Coverage = {ic:.1f}x",
                          "Biện pháp": "Đánh giá khả năng refinancing"})

        if ratios.get("net_margin", 0) and ratios["net_margin"] < 5:
            risks.append({"Category": "Hoạt động", "Rủi ro": "Biên lợi nhuận mỏng",
                          "Impact": "High", "Likelihood": "High",
                          "Mô tả": f"Net Margin = {ratios['net_margin']:.1f}%",
                          "Biện pháp": "Phân tích pricing power và cost structure"})

        if ratios.get("current_ratio", 2) < 1:
            risks.append({"Category": "Thanh khoản", "Rủi ro": "Thanh khoản ngắn hạn",
                          "Impact": "High", "Likelihood": "Medium",
                          "Mô tả": f"Current Ratio = {ratios['current_ratio']:.2f}x < 1",
                          "Biện pháp": "Kiểm tra credit facilities & covenant"})

        # Market risk
        beta = info.get("beta")
        if beta:
            risks.append({"Category": "Thị trường", "Rủi ro": "Biến động thị trường (Beta)",
                          "Impact": "High" if beta > 1.5 else ("Medium" if beta > 1 else "Low"),
                          "Likelihood": "Medium",
                          "Mô tả": f"Beta = {beta:.2f}",
                          "Biện pháp": "Diversification, hedging"})

        # Always add macro & ESG
        risks.append({"Category": "Vĩ mô", "Rủi ro": "Biến động lãi suất VN",
                      "Impact": "Medium", "Likelihood": "Medium",
                      "Mô tả": "Lãi suất điều chỉnh ảnh hưởng chi phí vốn",
                      "Biện pháp": "Stress test với WACC +2-3%"})
        risks.append({"Category": "Vĩ mô", "Rủi ro": "Tỷ giá USD/VND",
                      "Impact": "Medium", "Likelihood": "Low",
                      "Mô tả": "Ảnh hưởng doanh nghiệp có nợ/doanh thu USD",
                      "Biện pháp": "Kiểm tra exposure FX"})

        if risks:
            df_risk = pd.DataFrame(risks)

            # Risk matrix plot
            impact_map = {"High": 3, "Medium": 2, "Low": 1}
            likelihood_map = {"High": 3, "Medium": 2, "Low": 1}
            color_map = {"Tài chính": "#e53e3e", "Hoạt động": "#d69e2e", "Thanh khoản": "#fc8181",
                        "Thị trường": "#667eea", "Vĩ mô": "#a0aec0"}

            fig_matrix = go.Figure()
            for _, row in df_risk.iterrows():
                x_val = likelihood_map.get(row["Likelihood"], 2)
                y_val = impact_map.get(row["Impact"], 2)
                jitter_x = np.random.uniform(-0.15, 0.15)
                jitter_y = np.random.uniform(-0.15, 0.15)
                fig_matrix.add_trace(go.Scatter(
                    x=[x_val + jitter_x], y=[y_val + jitter_y],
                    mode="markers+text",
                    marker=dict(size=18, color=color_map.get(row["Category"], "#718096")),
                    text=[row["Rủi ro"][:20]],
                    textposition="top center",
                    textfont=dict(size=10),
                    name=row["Category"],
                    hovertext=f"{row['Rủi ro']}<br>{row['Mô tả']}",
                    hoverinfo="text",
                    showlegend=False,
                ))

            # Add colored zones
            for x0, x1, y0, y1, color in [
                (0.5, 1.5, 0.5, 1.5, "rgba(200,255,200,0.3)"),
                (1.5, 2.5, 0.5, 1.5, "rgba(255,255,200,0.3)"),
                (0.5, 1.5, 1.5, 2.5, "rgba(255,255,200,0.3)"),
                (2.5, 3.5, 0.5, 1.5, "rgba(255,230,200,0.3)"),
                (1.5, 2.5, 1.5, 2.5, "rgba(255,230,200,0.3)"),
                (0.5, 1.5, 2.5, 3.5, "rgba(255,230,200,0.3)"),
                (2.5, 3.5, 1.5, 2.5, "rgba(255,200,200,0.3)"),
                (1.5, 2.5, 2.5, 3.5, "rgba(255,200,200,0.3)"),
                (2.5, 3.5, 2.5, 3.5, "rgba(255,150,150,0.3)"),
            ]:
                fig_matrix.add_shape(type="rect", x0=x0, x1=x1, y0=y0, y1=y1,
                                    fillcolor=color, line_width=0)

            fig_matrix.update_layout(
                height=380,
                xaxis=dict(title="Likelihood", tickvals=[1, 2, 3], ticktext=["Low", "Medium", "High"], range=[0.5, 3.5]),
                yaxis=dict(title="Impact", tickvals=[1, 2, 3], ticktext=["Low", "Medium", "High"], range=[0.5, 3.5]),
                margin=dict(l=0, r=0, t=20, b=0),
                plot_bgcolor="white", paper_bgcolor="white",
            )
            st.plotly_chart(fig_matrix, use_container_width=True)

            # Risk table
            st.markdown("---")
            st.markdown("### Chi tiết rủi ro")
            st.dataframe(
                df_risk[["Category", "Rủi ro", "Impact", "Likelihood", "Mô tả", "Biện pháp"]],
                use_container_width=True,
                hide_index=True,
            )

    # ─── TAB 2: Volatility ───
    with tab2:
        if not price_df.empty:
            st.markdown("### Phân tích Biến động & Value at Risk")

            returns = price_df["Close"].pct_change().dropna()
            annual_vol = returns.std() * np.sqrt(252) * 100
            beta_val = info.get("beta", 1.0)

            # Rolling volatility
            rolling_vol = returns.rolling(30).std() * np.sqrt(252) * 100
            fig_vol = go.Figure()
            fig_vol.add_trace(go.Scatter(
                x=rolling_vol.index, y=rolling_vol.values,
                fill="tozeroy", fillcolor="rgba(102, 126, 234, 0.2)",
                line=dict(color="#667eea", width=1.5),
                name="30-day Rolling Vol (%)",
            ))
            fig_vol.update_layout(
                title=f"Rolling 30-day Volatility | Annual Vol: {annual_vol:.1f}%",
                height=280, margin=dict(l=0, r=0, t=40, b=0),
                plot_bgcolor="white", paper_bgcolor="white",
            )
            st.plotly_chart(fig_vol, use_container_width=True)

            # VaR calculations
            st.markdown("---")
            st.markdown("### Value at Risk (VaR)")
            col1, col2 = st.columns(2)
            with col1:
                investment = st.number_input("Giá trị đầu tư (VND triệu)", value=100.0, step=10.0)
                confidence = st.slider("Confidence Level %", 90, 99, 95)

            with col2:
                var_1d = np.percentile(returns, 100 - confidence) * investment
                var_10d = var_1d * np.sqrt(10)
                cvar_1d = returns[returns <= np.percentile(returns, 100 - confidence)].mean() * investment

                st.metric("VaR 1 ngày", f"{var_1d:.2f}M VND", help=f"Max loss at {confidence}% confidence, 1 day")
                st.metric("VaR 10 ngày", f"{var_10d:.2f}M VND")
                st.metric("CVaR (Expected Shortfall)", f"{cvar_1d:.2f}M VND",
                          help="Average loss beyond VaR threshold")

            # Return distribution
            fig_dist = go.Figure()
            fig_dist.add_trace(go.Histogram(
                x=returns * 100,
                nbinsx=50,
                name="Daily Returns",
                marker_color="#667eea",
                opacity=0.7,
            ))
            var_threshold = np.percentile(returns, 100 - confidence) * 100
            fig_dist.add_vline(x=var_threshold, line_dash="dash", line_color="red",
                               annotation_text=f"VaR {confidence}%: {var_threshold:.2f}%")
            fig_dist.update_layout(
                title="Phân phối lợi nhuận hàng ngày",
                xaxis_title="Daily Return (%)",
                height=280,
                margin=dict(l=0, r=0, t=40, b=0),
                plot_bgcolor="white", paper_bgcolor="white",
            )
            st.plotly_chart(fig_dist, use_container_width=True)

        else:
            st.info("Không tải được dữ liệu giá để phân tích volatility.")

    # ─── TAB 3: Monte Carlo ───
    with tab3:
        st.markdown("### 🎲 Monte Carlo Price Simulation")
        st.caption("Mô phỏng 1,000 kịch bản giá cổ phiếu trong tương lai")

        if not price_df.empty:
            current_price = price_df["Close"].iloc[-1]
            returns_mc = price_df["Close"].pct_change().dropna()
            mu = returns_mc.mean()
            sigma = returns_mc.std()

            col_mc1, col_mc2 = st.columns(2)
            with col_mc1:
                n_simulations = st.slider("Số kịch bản", 100, 1000, 500, step=100)
                n_days = st.slider("Số ngày dự phóng", 30, 365, 180, step=30)
            with col_mc2:
                st.metric("Giá hiện tại", f"{current_price:,.0f}")
                st.metric("Annual Return (historical)", f"{mu * 252 * 100:.1f}%")
                st.metric("Annual Volatility", f"{sigma * np.sqrt(252) * 100:.1f}%")

            # Run simulation
            np.random.seed(42)
            simulation_df = pd.DataFrame()
            for i in range(n_simulations):
                daily_returns = np.random.normal(mu, sigma, n_days)
                price_series = [current_price]
                for r in daily_returns:
                    price_series.append(price_series[-1] * (1 + r))
                simulation_df[i] = price_series

            fig_mc = go.Figure()
            # Plot sample paths
            sample_paths = min(100, n_simulations)
            for i in range(sample_paths):
                fig_mc.add_trace(go.Scatter(
                    y=simulation_df[i],
                    mode="lines",
                    line=dict(width=0.5, color="rgba(102, 126, 234, 0.15)"),
                    showlegend=False,
                ))

            # Percentile bands
            p10 = simulation_df.quantile(0.10, axis=1)
            p50 = simulation_df.quantile(0.50, axis=1)
            p90 = simulation_df.quantile(0.90, axis=1)

            fig_mc.add_trace(go.Scatter(y=p90, mode="lines", name="P90 (Bull)",
                                       line=dict(color="#38a169", width=2.5)))
            fig_mc.add_trace(go.Scatter(y=p50, mode="lines", name="P50 (Base)",
                                       line=dict(color="#3182ce", width=2.5, dash="dash")))
            fig_mc.add_trace(go.Scatter(y=p10, mode="lines", name="P10 (Bear)",
                                       line=dict(color="#e53e3e", width=2.5)))
            fig_mc.add_hline(y=current_price, line_dash="dot", line_color="#718096",
                            annotation_text="Giá hiện tại")
            fig_mc.update_layout(
                title=f"Monte Carlo: {n_simulations} kịch bản × {n_days} ngày",
                height=380,
                margin=dict(l=0, r=0, t=50, b=0),
                legend=dict(orientation="h"),
                plot_bgcolor="white", paper_bgcolor="white",
            )
            st.plotly_chart(fig_mc, use_container_width=True)

            # Final price distribution
            final_prices = simulation_df.iloc[-1]
            p10_final = float(p10.iloc[-1])
            p50_final = float(p50.iloc[-1])
            p90_final = float(p90.iloc[-1])
            prob_above = (final_prices > current_price).mean() * 100

            col_res1, col_res2, col_res3, col_res4 = st.columns(4)
            col_res1.metric("P10 (Bear)", f"{p10_final:,.0f}", f"{(p10_final/current_price-1)*100:+.1f}%")
            col_res2.metric("P50 (Base)", f"{p50_final:,.0f}", f"{(p50_final/current_price-1)*100:+.1f}%")
            col_res3.metric("P90 (Bull)", f"{p90_final:,.0f}", f"{(p90_final/current_price-1)*100:+.1f}%")
            col_res4.metric("P(tăng giá)", f"{prob_above:.0f}%")
        else:
            st.info("Không có dữ liệu giá để chạy Monte Carlo.")
