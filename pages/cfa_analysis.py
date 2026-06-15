import streamlit as st
import plotly.graph_objects as go
import pandas as pd
import numpy as np
from utils.data_fetcher import get_stock_info, get_financials, calculate_ratios, altman_z_score


def show(ticker: str):
    st.markdown(f"""
    <div class="main-header">
        <h1>🎯 {ticker} — Phân tích CFA Framework</h1>
        <p>Investment Thesis · Quality Score · Altman Z-Score · Beneish M-Score · Red/Green Flags</p>
    </div>
    """, unsafe_allow_html=True)

    info = get_stock_info(ticker)
    financials = get_financials(ticker)
    ratios = calculate_ratios(financials, info)
    z_data = altman_z_score(financials)

    tab1, tab2, tab3, tab4 = st.tabs([
        "🏆 Quality Score",
        "⚖️ Altman Z-Score",
        "🔍 Beneish M-Score",
        "🚩 Red / Green Flags"
    ])

    # ─── TAB 1: Quality Score ───
    with tab1:
        st.markdown("### Bộ chỉ số chất lượng doanh nghiệp (CFA framework)")

        scores = []
        details = []

        def score_metric(name, val, good_threshold, max_score=10, higher_better=True, description=""):
            if val is None:
                return 0, f"⚪ **{name}**: N/A — Không đủ dữ liệu"
            if higher_better:
                raw = min(val / good_threshold, 1.5) / 1.5
            else:
                raw = min(good_threshold / max(val, 0.01), 1.5) / 1.5
            s = round(raw * max_score, 1)
            icon = "🟢" if raw > 0.7 else ("🟡" if raw > 0.4 else "🔴")
            return s, f"{icon} **{name}**: `{val:.2f}` — {description}"

        s1, d1 = score_metric("ROE", ratios.get("roe"), 15, description="Threshold tốt: >15%")
        s2, d2 = score_metric("Net Margin", ratios.get("net_margin"), 10, description="Threshold tốt: >10%")
        s3, d3 = score_metric("EBITDA Margin", ratios.get("ebitda_margin"), 20, description="Threshold tốt: >20%")
        s4, d4 = score_metric("Interest Coverage", ratios.get("interest_coverage"), 5, description="Threshold tốt: >5x")
        s5, d5 = score_metric("Current Ratio", ratios.get("current_ratio"), 1.5, description="Threshold tốt: >1.5x")
        s6, d6 = score_metric("Cash Conversion", ratios.get("cash_conversion"), 0.8, description="OCF/NI > 80%")
        s7, d7 = score_metric("Debt/EBITDA", ratios.get("debt_ebitda"), 2.0, higher_better=False, description="Threshold tốt: <2x")
        s8, d8 = score_metric("CFO/Debt", ratios.get("cfo_debt"), 0.2, description="Threshold tốt: >0.2x")

        all_scores = [s1, s2, s3, s4, s5, s6, s7, s8]
        all_details = [d1, d2, d3, d4, d5, d6, d7, d8]
        total_score = sum(s for s in all_scores if s > 0)
        max_possible = 80
        pct = total_score / max_possible * 100

        col1, col2 = st.columns([1, 1])

        with col1:
            # Gauge chart
            fig_gauge = go.Figure(go.Indicator(
                mode="gauge+number+delta",
                value=pct,
                title={"text": "Điểm chất lượng tổng hợp", "font": {"size": 16}},
                number={"suffix": "/100", "font": {"size": 28}},
                gauge={
                    "axis": {"range": [0, 100], "tickwidth": 1},
                    "bar": {"color": "#3182ce"},
                    "steps": [
                        {"range": [0, 40], "color": "#fed7d7"},
                        {"range": [40, 70], "color": "#fef3c7"},
                        {"range": [70, 100], "color": "#c6f6d5"},
                    ],
                    "threshold": {
                        "line": {"color": "red", "width": 4},
                        "thickness": 0.75,
                        "value": 60,
                    },
                },
            ))
            fig_gauge.update_layout(height=280, margin=dict(l=20, r=20, t=40, b=20))
            st.plotly_chart(fig_gauge, use_container_width=True)

            if pct >= 70:
                st.success(f"✅ **Chất lượng CAO** — {pct:.0f}/100\nDoanh nghiệp có nền tảng tài chính vững chắc.")
            elif pct >= 50:
                st.warning(f"⚠️ **Chất lượng TRUNG BÌNH** — {pct:.0f}/100\nCần theo dõi một số chỉ số.")
            else:
                st.error(f"🔴 **Chất lượng THẤP** — {pct:.0f}/100\nNhiều chỉ số dưới ngưỡng an toàn.")

        with col2:
            # Radar chart
            categories = ["ROE", "Net Margin", "EBITDA\nMargin", "Interest\nCoverage",
                          "Current\nRatio", "Cash\nConversion", "Debt\n(Inv)", "CFO/Debt"]
            vals = [s / 10 * 100 for s in all_scores]
            fig_radar = go.Figure()
            fig_radar.add_trace(go.Scatterpolar(
                r=vals + [vals[0]],
                theta=categories + [categories[0]],
                fill="toself",
                fillcolor="rgba(49, 130, 206, 0.25)",
                line=dict(color="#3182ce", width=2),
                name=ticker,
            ))
            fig_radar.update_layout(
                polar=dict(radialaxis=dict(visible=True, range=[0, 100])),
                showlegend=False,
                height=280,
                margin=dict(l=30, r=30, t=30, b=30),
            )
            st.plotly_chart(fig_radar, use_container_width=True)

        st.markdown("---")
        st.markdown("### Chi tiết từng tiêu chí")
        for det in all_details:
            st.markdown(det)

    # ─── TAB 2: Altman Z-Score ───
    with tab2:
        st.markdown("### Altman Z''-Score (Non-manufacturing)")
        st.caption("Z'' > 2.6: Safe Zone | 1.1–2.6: Grey Zone | < 1.1: Distress Zone")

        if z_data:
            z = z_data.get("z_score", 0)
            zone = z_data.get("zone", "")

            col1, col2 = st.columns(2)
            with col1:
                fig_z = go.Figure(go.Indicator(
                    mode="gauge+number",
                    value=z,
                    title={"text": "Altman Z''-Score", "font": {"size": 16}},
                    gauge={
                        "axis": {"range": [0, 5], "tickwidth": 1},
                        "bar": {"color": "#3182ce"},
                        "steps": [
                            {"range": [0, 1.1], "color": "#fed7d7"},
                            {"range": [1.1, 2.6], "color": "#fef3c7"},
                            {"range": [2.6, 5], "color": "#c6f6d5"},
                        ],
                    },
                ))
                fig_z.update_layout(height=250, margin=dict(l=20, r=20, t=40, b=20))
                st.plotly_chart(fig_z, use_container_width=True)
                st.markdown(f"**Kết luận: {zone}**")

            with col2:
                st.markdown("#### Phân rã các hệ số X")
                x_labels = {
                    "X1": "Working Capital / Total Assets",
                    "X2": "Retained Earnings / Total Assets",
                    "X3": "EBIT / Total Assets",
                    "X4": "Book Equity / Total Liabilities",
                }
                weights = {"X1": 6.56, "X2": 3.26, "X3": 6.72, "X4": 1.05}
                for k, label in x_labels.items():
                    val = z_data.get(k)
                    weighted = (val or 0) * weights[k]
                    if val is not None:
                        icon = "🟢" if val > 0 else "🔴"
                        st.markdown(f"{icon} **{k}** = `{val:.3f}` → đóng góp `{weighted:.2f}` — _{label}_")

                st.markdown("---")
                st.markdown(f"""
                **Công thức Z'' = 6.56·X1 + 3.26·X2 + 6.72·X3 + 1.05·X4**
                
                | Zone | Ngưỡng | Ý nghĩa |
                |------|--------|---------|
                | 🟢 Safe | > 2.6 | Tài chính lành mạnh |
                | 🟡 Grey | 1.1 – 2.6 | Theo dõi chặt |
                | 🔴 Distress | < 1.1 | Rủi ro phá sản cao |
                """)
        else:
            st.info("Không đủ dữ liệu để tính Altman Z-Score. Cần Balance Sheet và Income Statement.")

    # ─── TAB 3: Beneish M-Score ───
    with tab3:
        st.markdown("### Beneish M-Score — Phát hiện thao túng BCTC")
        st.caption("M > -1.78: High risk | M > -2.22: Possible | M ≤ -2.22: Unlikely manipulator")

        IS = financials["income_stmt"]
        BS = financials["balance_sheet"]

        if IS.empty or BS.empty or len(IS.columns) < 2:
            st.info("Cần ít nhất 2 năm dữ liệu để tính Beneish M-Score.")
        else:
            try:
                y0, y1 = IS.columns[0], IS.columns[1]

                def sg(df, key, col):
                    try:
                        return float(df.loc[key, col])
                    except Exception:
                        return None

                rev0 = sg(IS, "Total Revenue", y0)
                rev1 = sg(IS, "Total Revenue", y1)
                gp0 = sg(IS, "Gross Profit", y0)
                gp1 = sg(IS, "Gross Profit", y1)
                ar0 = sg(BS, "Accounts Receivable", y0)
                ar1 = sg(BS, "Accounts Receivable", y1)
                ta0 = sg(BS, "Total Assets", y0)
                ta1 = sg(BS, "Total Assets", y1)
                ca0 = sg(BS, "Current Assets", y0)
                ca1 = sg(BS, "Current Assets", y1)
                ppe0 = sg(BS, "Net PPE", y0)
                ppe1 = sg(BS, "Net PPE", y1)
                dep0 = sg(IS, "Depreciation And Amortization In Income Statement", y0)
                dep1 = sg(IS, "Depreciation And Amortization In Income Statement", y1)
                sga0 = sg(IS, "Selling General And Administration", y0)
                sga1 = sg(IS, "Selling General And Administration", y1)
                ni0 = sg(IS, "Net Income", y0)
                wc_change = None
                lt_debt0 = sg(BS, "Total Debt", y0)
                lt_debt1 = sg(BS, "Total Debt", y1)

                beneish = {}
                if ar0 and ar1 and rev0 and rev1 and rev0 != 0 and rev1 != 0:
                    beneish["DSRI"] = (ar0 / rev0) / (ar1 / rev1)
                if gp0 and gp1 and rev0 and rev1 and rev0 != 0 and rev1 != 0:
                    gm0 = gp0 / rev0
                    gm1 = gp1 / rev1
                    beneish["GMI"] = gm1 / gm0 if gm0 != 0 else None
                if ta0 and ta1 and ca0 and ca1 and ppe0 and ppe1:
                    aqi0 = 1 - (ca0 + ppe0) / ta0 if ta0 else None
                    aqi1 = 1 - (ca1 + ppe1) / ta1 if ta1 else None
                    beneish["AQI"] = aqi0 / aqi1 if (aqi0 and aqi1 and aqi1 != 0) else None
                if rev0 and rev1 and rev1 != 0:
                    beneish["SGI"] = rev0 / rev1
                if dep0 and dep1 and ppe0 and ppe1 and ppe0 != 0 and ppe1 != 0:
                    beneish["DEPI"] = (dep1 / ppe1) / (dep0 / ppe0) if dep0 / ppe0 != 0 else None
                if sga0 and sga1 and rev0 and rev1 and rev0 != 0 and rev1 != 0:
                    beneish["SGAI"] = (sga0 / rev0) / (sga1 / rev1) if sga1 / rev1 != 0 else None
                if lt_debt0 and lt_debt1 and ta0 and ta1 and ta0 != 0 and ta1 != 0:
                    beneish["LVGI"] = (lt_debt0 / ta0) / (lt_debt1 / ta1) if lt_debt1 / ta1 != 0 else None

                # Simplified TATA
                if ni0 and dep0 and ta0:
                    beneish["TATA"] = (ni0 - dep0) / ta0 if ta0 != 0 else None

                # M-Score formula
                weights = {
                    "DSRI": 0.920, "GMI": 0.528, "AQI": 0.404, "SGI": 0.892,
                    "DEPI": 0.115, "SGAI": -0.172, "LVGI": -0.327, "TATA": 4.679,
                }
                m_score = -4.84
                for k, w in weights.items():
                    if beneish.get(k) is not None:
                        m_score += w * beneish[k]

                col1, col2 = st.columns(2)
                with col1:
                    if m_score > -1.78:
                        st.error(f"🔴 **M-Score = {m_score:.2f}** → HIGH RISK (Likely Manipulator)")
                        st.markdown("**Khuyến nghị:** Forensic audit, kiểm tra chi tiết AR và doanh thu")
                    elif m_score > -2.22:
                        st.warning(f"🟡 **M-Score = {m_score:.2f}** → MEDIUM RISK (Possible Manipulator)")
                        st.markdown("**Khuyến nghị:** Deep-dive receivables và revenue recognition")
                    else:
                        st.success(f"🟢 **M-Score = {m_score:.2f}** → LOW RISK (Unlikely Manipulator)")
                        st.markdown("**Kết luận:** BCTC có khả năng đáng tin cậy")

                with col2:
                    thresholds = {
                        "DSRI": 1.465, "GMI": 1.193, "AQI": 1.254, "SGI": 1.607,
                        "DEPI": 1.082, "SGAI": 1.041, "LVGI": 1.0, "TATA": 0.031,
                    }
                    rows = []
                    for k, val in beneish.items():
                        if val is not None:
                            alert = val > thresholds.get(k, 999)
                            icon = "🔴" if alert else "🟢"
                            rows.append({"Biến": k, "Giá trị": round(val, 3), "Ngưỡng cảnh báo": thresholds.get(k, "—"), "Tình trạng": icon})
                    if rows:
                        st.dataframe(pd.DataFrame(rows).set_index("Biến"), use_container_width=True)

            except Exception as e:
                st.error(f"Lỗi tính Beneish: {e}")

    # ─── TAB 4: Red/Green Flags ───
    with tab4:
        st.markdown("### 🚩 Red Flags & ✅ Green Flags")
        st.caption("Dựa trên CFA Framework và chuẩn PE/M&A Vietnam")

        red_flags = []
        green_flags = []
        yellow_flags = []

        # Profitability flags
        net_margin = ratios.get("net_margin")
        if net_margin is not None:
            if net_margin < 0:
                red_flags.append("🔴 Net Margin âm — doanh nghiệp đang thua lỗ")
            elif net_margin < 5:
                yellow_flags.append("🟡 Net Margin dưới 5% — biên lợi nhuận mỏng, dễ bị xói mòn")
            else:
                green_flags.append(f"✅ Net Margin = {net_margin:.1f}% — biên lợi nhuận lành mạnh")

        roe = ratios.get("roe")
        if roe is not None:
            if roe > 15:
                green_flags.append(f"✅ ROE = {roe:.1f}% — vượt ngưỡng tốt (>15%)")
            elif roe > 0:
                yellow_flags.append(f"🟡 ROE = {roe:.1f}% — chưa đạt ngưỡng lý tưởng")
            else:
                red_flags.append(f"🔴 ROE âm ({roe:.1f}%) — đang phá hủy giá trị cổ đông")

        # Leverage flags
        debt_ebitda = ratios.get("debt_ebitda")
        if debt_ebitda is not None:
            if debt_ebitda > 4:
                red_flags.append(f"🔴 Debt/EBITDA = {debt_ebitda:.1f}x — đòn bẩy NGUY HIỂM (>4x)")
            elif debt_ebitda > 2.5:
                yellow_flags.append(f"🟡 Debt/EBITDA = {debt_ebitda:.1f}x — đòn bẩy cần theo dõi")
            else:
                green_flags.append(f"✅ Debt/EBITDA = {debt_ebitda:.1f}x — cấu trúc nợ an toàn")

        ic = ratios.get("interest_coverage")
        if ic is not None:
            if ic < 2:
                red_flags.append(f"🔴 Interest Coverage = {ic:.1f}x — không đủ trả lãi từ EBIT")
            elif ic < 5:
                yellow_flags.append(f"🟡 Interest Coverage = {ic:.1f}x — biên an toàn mỏng")
            else:
                green_flags.append(f"✅ Interest Coverage = {ic:.1f}x — khả năng trả lãi tốt")

        # Cash quality flags
        ccr = ratios.get("cash_conversion")
        if ccr is not None:
            if ccr < 0.5:
                red_flags.append(f"🔴 Cash Conversion = {ccr:.2f} — lợi nhuận không chuyển thành tiền!")
            elif ccr < 0.8:
                yellow_flags.append(f"🟡 Cash Conversion = {ccr:.2f} — chất lượng lợi nhuận trung bình")
            else:
                green_flags.append(f"✅ Cash Conversion = {ccr:.2f} — lợi nhuận chất lượng cao")

        # Liquidity
        cr = ratios.get("current_ratio")
        if cr is not None:
            if cr < 1:
                red_flags.append(f"🔴 Current Ratio = {cr:.2f}x — rủi ro thanh khoản ngắn hạn")
            elif cr > 1.5:
                green_flags.append(f"✅ Current Ratio = {cr:.2f}x — thanh khoản tốt")

        # Z-Score flags
        if z_data:
            z = z_data.get("z_score", 0)
            if z < 1.1:
                red_flags.append(f"🔴 Altman Z'' = {z:.2f} — Distress Zone, rủi ro phá sản cao")
            elif z < 2.6:
                yellow_flags.append(f"🟡 Altman Z'' = {z:.2f} — Grey Zone, cần theo dõi")
            else:
                green_flags.append(f"✅ Altman Z'' = {z:.2f} — Safe Zone")

        col1, col2, col3 = st.columns(3)
        with col1:
            st.markdown("#### 🔴 Red Flags")
            if red_flags:
                for f in red_flags:
                    st.markdown(f)
            else:
                st.success("Không có red flag nghiêm trọng!")

        with col2:
            st.markdown("#### 🟡 Watch Flags")
            if yellow_flags:
                for f in yellow_flags:
                    st.markdown(f)
            else:
                st.success("Không có cảnh báo vàng.")

        with col3:
            st.markdown("#### ✅ Green Flags")
            if green_flags:
                for f in green_flags:
                    st.markdown(f)
            else:
                st.warning("Chưa có green flag rõ ràng.")

        # Investment thesis prompts
        st.markdown("---")
        st.markdown("### 📝 Investment Thesis — Gợi ý khung tư duy")
        st.markdown(f"""
        **Q1 — Tại sao {ticker} tồn tại và không bị thay thế?**
        > _(Điền vào: Moat là gì? Chi phí chuyển đổi? Network effect? License?)_
        
        **Q2 — Tại sao đây là thời điểm phân tích?**
        > _(Có inflection point? Thay đổi chiến lược? Chu kỳ kinh doanh?)_
        
        **Q3 — Thị trường đang định giá sai điều gì?**
        > _(Reverse DCF: Thị trường price in growth bao nhiêu? Gap thực tế vs kỳ vọng?)_
        """)
        thesis_notes = st.text_area("Ghi chú Investment Thesis của bạn:", height=150,
                                    placeholder="VD: VNM có moat thương hiệu mạnh tại VN, 60% market share sữa...",
                                    key="thesis_notes")
        if thesis_notes:
            st.session_state["thesis"] = thesis_notes
