import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
import numpy as np
from utils.data_fetcher import get_stock_info, get_financials, calculate_ratios, dupont_analysis


def fmt(val, suffix="", decimals=1, scale=1):
    if val is None:
        return "—"
    val = val / scale
    if abs(val) >= 1e9:
        return f"{val/1e9:.{decimals}f}B{suffix}"
    elif abs(val) >= 1e6:
        return f"{val/1e6:.{decimals}f}M{suffix}"
    elif abs(val) >= 1e3:
        return f"{val/1e3:.{decimals}f}K{suffix}"
    return f"{val:.{decimals}f}{suffix}"


def color_val(val, positive_is_good=True):
    if val is None:
        return "—"
    if isinstance(val, str):
        return val
    if positive_is_good:
        return f"{'🟢' if val > 0 else '🔴'} {val:.2f}"
    else:
        return f"{'🔴' if val > 0 else '🟢'} {val:.2f}"


def show(ticker: str):
    st.markdown(f"""
    <div class="main-header">
        <h1>📋 {ticker} — Báo cáo tài chính & Chỉ số</h1>
        <p>Income Statement · Balance Sheet · Cash Flow · Key Ratios · DuPont</p>
    </div>
    """, unsafe_allow_html=True)

    info = get_stock_info(ticker)
    financials = get_financials(ticker)
    ratios = calculate_ratios(financials, info)
    dupont = dupont_analysis(financials)

    IS = financials["income_stmt"]
    BS = financials["balance_sheet"]
    CF = financials["cash_flow"]

    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "📊 Chỉ số tổng hợp",
        "📈 Income Statement",
        "🏦 Balance Sheet",
        "💵 Cash Flow",
        "🔬 DuPont Analysis"
    ])

    # ─── TAB 1: Key Ratios Dashboard ───
    with tab1:
        st.markdown("### Profitability")
        cols = st.columns(4)
        metrics_prof = [
            ("Gross Margin", ratios.get("gross_margin"), "%"),
            ("EBITDA Margin", ratios.get("ebitda_margin"), "%"),
            ("Net Margin", ratios.get("net_margin"), "%"),
            ("ROE", ratios.get("roe"), "%"),
        ]
        for col, (lbl, val, sfx) in zip(cols, metrics_prof):
            with col:
                v_str = f"{val:.1f}{sfx}" if val is not None else "N/A"
                color = "#38a169" if (val or 0) > 0 else "#e53e3e"
                st.markdown(f"""
                <div class="metric-card">
                    <div class="metric-value" style="color:{color}">{v_str}</div>
                    <div class="metric-label">{lbl}</div>
                </div>""", unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown("### Leverage & Solvency")
        cols2 = st.columns(4)
        metrics_lev = [
            ("Debt / EBITDA", ratios.get("debt_ebitda"), "x", False, [(0,2,"🟢"),(2,3,"🟡"),(3,99,"🔴")]),
            ("Interest Coverage", ratios.get("interest_coverage"), "x", True, [(5,99,"🟢"),(2,5,"🟡"),(0,2,"🔴")]),
            ("Current Ratio", ratios.get("current_ratio"), "x", True, [(1.5,99,"🟢"),(1,1.5,"🟡"),(0,1,"🔴")]),
            ("Debt / Equity", ratios.get("debt_equity"), "x", False, [(0,1,"🟢"),(1,2,"🟡"),(2,99,"🔴")]),
        ]
        for col, (lbl, val, sfx, higher_better, thresholds) in zip(cols2, metrics_lev):
            with col:
                if val is not None:
                    icon = "⚪"
                    for lo, hi, ic in thresholds:
                        if lo <= val < hi:
                            icon = ic
                            break
                    v_str = f"{icon} {val:.2f}{sfx}"
                else:
                    v_str = "N/A"
                st.markdown(f"""
                <div class="metric-card">
                    <div class="metric-value" style="font-size:1.4rem">{v_str}</div>
                    <div class="metric-label">{lbl}</div>
                </div>""", unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown("### Market Multiples")
        cols3 = st.columns(4)
        metrics_mkt = [
            ("P/E (TTM)", ratios.get("trailingPE"), "x"),
            ("P/E (Forward)", ratios.get("forwardPE"), "x"),
            ("P/B", ratios.get("priceToBook"), "x"),
            ("EV/EBITDA", ratios.get("enterpriseToEbitda"), "x"),
        ]
        for col, (lbl, val, sfx) in zip(cols3, metrics_mkt):
            with col:
                v_str = f"{val:.1f}{sfx}" if val else "N/A"
                st.markdown(f"""
                <div class="metric-card">
                    <div class="metric-value">{v_str}</div>
                    <div class="metric-label">{lbl}</div>
                </div>""", unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown("### Efficiency & Cash Quality")
        cols4 = st.columns(4)
        metrics_eff = [
            ("DSO (days)", ratios.get("dso"), " ngày"),
            ("DIO (days)", ratios.get("dio"), " ngày"),
            ("Cash Conv. Ratio", ratios.get("cash_conversion"), "x"),
            ("CFO / Debt", ratios.get("cfo_debt"), "x"),
        ]
        for col, (lbl, val, sfx) in zip(cols4, metrics_eff):
            with col:
                v_str = f"{val:.1f}{sfx}" if val is not None else "N/A"
                st.markdown(f"""
                <div class="metric-card">
                    <div class="metric-value">{v_str}</div>
                    <div class="metric-label">{lbl}</div>
                </div>""", unsafe_allow_html=True)

        # Margin trend chart
        if not IS.empty:
            st.markdown("---")
            st.markdown("### Xu hướng Margin (4 năm gần nhất)")
            years = [str(c)[:4] for c in IS.columns[:4]]
            rev = [IS.loc["Total Revenue", c] if "Total Revenue" in IS.index else None for c in IS.columns[:4]]
            ni = [IS.loc["Net Income", c] if "Net Income" in IS.index else None for c in IS.columns[:4]]
            gp = [IS.loc["Gross Profit", c] if "Gross Profit" in IS.index else None for c in IS.columns[:4]]

            gross_margins = [(g/r*100) if g and r and r!=0 else None for g, r in zip(gp, rev)]
            net_margins = [(n/r*100) if n and r and r!=0 else None for n, r in zip(ni, rev)]

            fig = go.Figure()
            fig.add_trace(go.Bar(x=years, y=[r/1e9 if r else 0 for r in rev], name="Revenue (B)", yaxis="y2",
                                 marker_color="rgba(99,179,237,0.4)", text=[f"{r/1e9:.1f}B" if r else "" for r in rev],
                                 textposition="outside"))
            fig.add_trace(go.Scatter(x=years, y=gross_margins, name="Gross Margin %",
                                     line=dict(color="#38a169", width=2.5), mode="lines+markers"))
            fig.add_trace(go.Scatter(x=years, y=net_margins, name="Net Margin %",
                                     line=dict(color="#e53e3e", width=2.5), mode="lines+markers"))
            fig.update_layout(
                height=320,
                margin=dict(l=0, r=0, t=20, b=0),
                yaxis=dict(title="Margin %", ticksuffix="%"),
                yaxis2=dict(title="Revenue", overlaying="y", side="right"),
                legend=dict(orientation="h"),
                plot_bgcolor="white", paper_bgcolor="white",
            )
            st.plotly_chart(fig, use_container_width=True)

    # ─── TAB 2: Income Statement ───
    with tab2:
        if not IS.empty:
            st.markdown("### Income Statement (tỷ đồng / USD)")
            df_display = IS.copy()
            df_display.columns = [str(c)[:4] for c in df_display.columns]
            df_display = df_display.applymap(lambda x: f"{x/1e9:,.1f}" if isinstance(x, (int, float)) else x)
            key_rows = ["Total Revenue", "Gross Profit", "EBIT", "EBITDA", "Net Income",
                        "Cost Of Revenue", "Operating Income", "Interest Expense"]
            display_rows = [r for r in key_rows if r in df_display.index]
            st.dataframe(df_display.loc[display_rows] if display_rows else df_display, use_container_width=True)
        else:
            st.warning("Không tải được Income Statement. Hãy thử upload thủ công.")
            _upload_section("income_stmt")

    # ─── TAB 3: Balance Sheet ───
    with tab3:
        if not BS.empty:
            st.markdown("### Balance Sheet")
            df_bs = BS.copy()
            df_bs.columns = [str(c)[:4] for c in df_bs.columns]
            df_bs = df_bs.applymap(lambda x: f"{x/1e9:,.1f}" if isinstance(x, (int, float)) else x)
            key_rows_bs = ["Total Assets", "Current Assets", "Cash And Cash Equivalents",
                           "Total Liabilities Net Minority Interest", "Current Liabilities",
                           "Total Debt", "Stockholders Equity", "Retained Earnings", "Inventory",
                           "Accounts Receivable"]
            display_rows_bs = [r for r in key_rows_bs if r in df_bs.index]
            st.dataframe(df_bs.loc[display_rows_bs] if display_rows_bs else df_bs, use_container_width=True)
        else:
            st.warning("Không tải được Balance Sheet.")
            _upload_section("balance_sheet")

    # ─── TAB 4: Cash Flow ───
    with tab4:
        if not CF.empty:
            st.markdown("### Cash Flow Statement")
            df_cf = CF.copy()
            df_cf.columns = [str(c)[:4] for c in df_cf.columns]
            df_cf = df_cf.applymap(lambda x: f"{x/1e9:,.1f}" if isinstance(x, (int, float)) else x)
            key_cf = ["Operating Cash Flow", "Investing Cash Flow", "Financing Cash Flow",
                      "Capital Expenditure", "Free Cash Flow", "Net Income From Continuing Operations"]
            display_cf = [r for r in key_cf if r in df_cf.index]
            st.dataframe(df_cf.loc[display_cf] if display_cf else df_cf, use_container_width=True)

            # FCF chart
            if "Operating Cash Flow" in CF.index and "Capital Expenditure" in CF.index:
                years_cf = [str(c)[:4] for c in CF.columns[:4]]
                ocf_vals = [CF.loc["Operating Cash Flow", c]/1e9 for c in CF.columns[:4]]
                capex_vals = [CF.loc["Capital Expenditure", c]/1e9 for c in CF.columns[:4]]
                fcf_vals = [o + c for o, c in zip(ocf_vals, capex_vals)]

                fig_cf = go.Figure()
                fig_cf.add_trace(go.Bar(x=years_cf, y=ocf_vals, name="OCF", marker_color="#38a169"))
                fig_cf.add_trace(go.Bar(x=years_cf, y=capex_vals, name="CapEx", marker_color="#fc8181"))
                fig_cf.add_trace(go.Scatter(x=years_cf, y=fcf_vals, name="FCF",
                                           mode="lines+markers", line=dict(color="#3182ce", width=2.5)))
                fig_cf.update_layout(
                    title="OCF / CapEx / FCF (B)",
                    height=280, barmode="group",
                    margin=dict(l=0, r=0, t=30, b=0),
                    plot_bgcolor="white", paper_bgcolor="white",
                    legend=dict(orientation="h"),
                )
                st.plotly_chart(fig_cf, use_container_width=True)
        else:
            st.warning("Không tải được Cash Flow.")

    # ─── TAB 5: DuPont ───
    with tab5:
        st.markdown("### 🔬 DuPont Analysis (3-Factor)")
        st.caption("ROE = Net Margin × Asset Turnover × Financial Leverage")

        if dupont.get("dupont"):
            records = dupont["dupont"]
            df_dp = pd.DataFrame(records).set_index("year")

            col_a, col_b = st.columns(2)
            with col_a:
                st.dataframe(df_dp.style.format({
                    "net_margin": "{:.1f}%",
                    "asset_turnover": "{:.2f}x",
                    "leverage": "{:.2f}x",
                    "roe": "{:.1f}%",
                }).background_gradient(subset=["roe"], cmap="RdYlGn"), use_container_width=True)

            with col_b:
                years_dp = [r["year"] for r in records]
                fig_dp = go.Figure()
                fig_dp.add_trace(go.Bar(x=years_dp, y=[r.get("net_margin") for r in records],
                                       name="Net Margin %", marker_color="#48bb78"))
                fig_dp.add_trace(go.Scatter(x=years_dp, y=[r.get("roe") for r in records],
                                           name="ROE %", mode="lines+markers",
                                           line=dict(color="#3182ce", width=3)))
                fig_dp.update_layout(
                    height=260, margin=dict(l=0, r=0, t=20, b=0),
                    legend=dict(orientation="h"),
                    plot_bgcolor="white", paper_bgcolor="white",
                )
                st.plotly_chart(fig_dp, use_container_width=True)

            # Explanation
            latest = records[0] if records else {}
            st.markdown("---")
            st.markdown(f"""
            **Đọc DuPont năm gần nhất:**
            - **Net Margin**: `{latest.get('net_margin', 0):.1f}%` — {('✅ Tốt' if (latest.get('net_margin') or 0) > 10 else '⚠️ Thấp')}
            - **Asset Turnover**: `{latest.get('asset_turnover', 0):.2f}x` — Hiệu quả sử dụng tài sản tạo doanh thu
            - **Financial Leverage**: `{latest.get('leverage', 0):.2f}x` — {('⚠️ Đòn bẩy cao' if (latest.get('leverage') or 0) > 3 else '✅ Vừa phải')}
            - **ROE tổng hợp**: `{latest.get('roe', 0):.1f}%` — {('✅ Chất lượng cao (margin-driven)' if (latest.get('net_margin') or 0) > 10 else '⚠️ Cần kiểm tra nguồn gốc')}
            """)
        else:
            st.info("Không đủ dữ liệu để tính DuPont. Tải BCTC để phân tích.")


def _upload_section(stmt_type: str):
    st.markdown("**📤 Upload BCTC thủ công (Excel/CSV)**")
    uploaded = st.file_uploader(f"Upload {stmt_type}", type=["xlsx", "csv"], key=f"upload_{stmt_type}")
    if uploaded:
        try:
            if uploaded.name.endswith(".csv"):
                df = pd.read_csv(uploaded, index_col=0)
            else:
                df = pd.read_excel(uploaded, index_col=0)
            st.dataframe(df, use_container_width=True)
            st.session_state[f"manual_{stmt_type}"] = df
        except Exception as e:
            st.error(f"Lỗi: {e}")
