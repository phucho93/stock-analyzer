import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
import json
import re
from datetime import date


def show(ticker: str):
    st.markdown(f"""
    <div class="main-header">
        <h1>📰 {ticker} — Báo cáo CTCK & Chuyên gia</h1>
        <p>Tổng hợp báo cáo phân tích · So sánh khuyến nghị · Consensus Chart</p>
    </div>
    """, unsafe_allow_html=True)

    # Initialize session state for reports
    if "analyst_reports" not in st.session_state:
        st.session_state["analyst_reports"] = []

    tab1, tab2, tab3 = st.tabs([
        "➕ Nhập báo cáo",
        "📊 Consensus & So sánh",
        "📁 Tất cả báo cáo"
    ])

    # ─── TAB 1: Input ───
    with tab1:
        st.markdown("### Thêm báo cáo phân tích mới")
        st.caption("Hỗ trợ: nhập tay, upload file (PDF/Word), link YouTube")

        input_method = st.radio(
            "Phương thức nhập:",
            ["✏️ Nhập thủ công", "📄 Upload file (PDF/Word)", "🎥 YouTube link"],
            horizontal=True
        )

        with st.form("add_report_form"):
            col1, col2 = st.columns(2)
            with col1:
                analyst_name = st.text_input("Tên chuyên gia / CTCK *", placeholder="VD: SSI Research, VNDIRECT...")
                report_date = st.date_input("Ngày báo cáo", value=date.today())
                recommendation = st.selectbox("Khuyến nghị *", [
                    "MUA MẠNH (Strong Buy)", "MUA (Buy)", "TRUNG TÍNH (Hold/Neutral)",
                    "BÁN (Sell)", "BÁN MẠNH (Strong Sell)"
                ])
            with col2:
                target_price = st.number_input("Giá mục tiêu (VND/đ)", min_value=0.0, step=100.0)
                upside_pct = st.number_input("Upside % kỳ vọng", step=0.5)
                time_horizon = st.selectbox("Horizon", ["3 tháng", "6 tháng", "12 tháng", "24 tháng"])

            key_thesis = st.text_area("Luận điểm chính (tóm tắt)", height=100,
                                      placeholder="VD: Tăng trưởng doanh thu 15%, mở rộng biên EBITDA, định giá hấp dẫn P/E 12x...")

            # Input method specific
            if input_method == "✏️ Nhập thủ công":
                full_content = st.text_area("Nội dung đầy đủ (tùy chọn)", height=150)
                source_url = st.text_input("Link báo cáo (tùy chọn)")
                uploaded_file = None
                youtube_url = None

            elif input_method == "📄 Upload file (PDF/Word)":
                uploaded_file = st.file_uploader(
                    "Upload file báo cáo",
                    type=["pdf", "docx", "doc", "txt"],
                    help="Hỗ trợ PDF, Word (.docx), text files"
                )
                source_url = st.text_input("Link gốc (tùy chọn)")
                full_content = None
                youtube_url = None

            elif input_method == "🎥 YouTube link":
                youtube_url = st.text_input("Link YouTube", placeholder="https://www.youtube.com/watch?v=...")
                source_url = youtube_url
                uploaded_file = None
                full_content = st.text_area("Ghi chú / tóm tắt video", height=100)

            submitted = st.form_submit_button("✅ Thêm báo cáo", use_container_width=True)

            if submitted and analyst_name:
                # Determine sentiment score
                rec_map = {
                    "MUA MẠNH (Strong Buy)": (5, "bullish"),
                    "MUA (Buy)": (4, "bullish"),
                    "TRUNG TÍNH (Hold/Neutral)": (3, "neutral"),
                    "BÁN (Sell)": (2, "bearish"),
                    "BÁN MẠNH (Strong Sell)": (1, "bearish"),
                }
                score, sentiment = rec_map.get(recommendation, (3, "neutral"))

                report = {
                    "id": len(st.session_state["analyst_reports"]) + 1,
                    "analyst": analyst_name,
                    "date": str(report_date),
                    "recommendation": recommendation,
                    "target_price": target_price,
                    "upside_pct": upside_pct,
                    "horizon": time_horizon,
                    "thesis": key_thesis,
                    "score": score,
                    "sentiment": sentiment,
                    "content": full_content or "",
                    "source_url": source_url or "",
                    "youtube_url": youtube_url or "",
                    "has_file": uploaded_file is not None,
                    "file_name": uploaded_file.name if uploaded_file else "",
                    "input_type": input_method,
                }

                # Try to extract text from file
                if uploaded_file:
                    try:
                        if uploaded_file.name.endswith(".txt"):
                            report["content"] = uploaded_file.read().decode("utf-8", errors="ignore")
                        elif uploaded_file.name.endswith(".pdf"):
                            try:
                                import pdfplumber
                                with pdfplumber.open(uploaded_file) as pdf:
                                    text = "\n".join(page.extract_text() or "" for page in pdf.pages[:5])
                                    report["content"] = text[:3000]
                            except ImportError:
                                report["content"] = f"[File PDF: {uploaded_file.name} — cài pdfplumber để đọc tự động]"
                        elif uploaded_file.name.endswith((".docx", ".doc")):
                            try:
                                from docx import Document
                                import io
                                doc = Document(io.BytesIO(uploaded_file.read()))
                                text = "\n".join([p.text for p in doc.paragraphs])
                                report["content"] = text[:3000]
                            except ImportError:
                                report["content"] = f"[File Word: {uploaded_file.name} — cài python-docx để đọc]"
                    except Exception as e:
                        report["content"] = f"[Không đọc được file: {e}]"

                st.session_state["analyst_reports"].append(report)
                st.success(f"✅ Đã thêm báo cáo từ **{analyst_name}**!")
                st.rerun()

    # ─── TAB 2: Consensus Charts ───
    with tab2:
        reports = st.session_state.get("analyst_reports", [])

        if not reports:
            st.info("Chưa có báo cáo nào. Hãy thêm báo cáo ở tab '➕ Nhập báo cáo'.")
            st.markdown("---")
            st.markdown("#### Preview: ví dụ sẽ hiển thị như thế nào")
            _show_sample_charts(ticker)
        else:
            df = pd.DataFrame(reports)

            # Summary metrics
            st.markdown("### 📊 Consensus Overview")
            col1, col2, col3, col4 = st.columns(4)

            total = len(df)
            bullish = len(df[df["sentiment"] == "bullish"])
            neutral = len(df[df["sentiment"] == "neutral"])
            bearish = len(df[df["sentiment"] == "bearish"])
            avg_target = df[df["target_price"] > 0]["target_price"].mean()
            avg_upside = df[df["upside_pct"] != 0]["upside_pct"].mean()

            with col1:
                st.markdown(f"""<div class="metric-card">
                    <div class="metric-value">{total}</div>
                    <div class="metric-label">Tổng báo cáo</div></div>""", unsafe_allow_html=True)
            with col2:
                pct_bull = bullish / total * 100 if total else 0
                st.markdown(f"""<div class="metric-card">
                    <div class="metric-value" style="color:#38a169">{bullish} ({pct_bull:.0f}%)</div>
                    <div class="metric-label">🟢 Tích cực (Buy)</div></div>""", unsafe_allow_html=True)
            with col3:
                st.markdown(f"""<div class="metric-card">
                    <div class="metric-value">{avg_target:,.0f}</div>
                    <div class="metric-label">Avg Target Price</div></div>""", unsafe_allow_html=True)
            with col4:
                color_up = "#38a169" if avg_upside > 0 else "#e53e3e"
                st.markdown(f"""<div class="metric-card">
                    <div class="metric-value" style="color:{color_up}">{avg_upside:+.1f}%</div>
                    <div class="metric-label">Avg Upside kỳ vọng</div></div>""", unsafe_allow_html=True)

            st.markdown("<br>", unsafe_allow_html=True)
            row1_c1, row1_c2 = st.columns(2)

            # Donut chart - Recommendation distribution
            with row1_c1:
                st.markdown("#### Phân phối khuyến nghị")
                rec_counts = df["recommendation"].value_counts()
                colors_map = {
                    "MUA MẠNH (Strong Buy)": "#276749",
                    "MUA (Buy)": "#38a169",
                    "TRUNG TÍNH (Hold/Neutral)": "#d69e2e",
                    "BÁN (Sell)": "#e53e3e",
                    "BÁN MẠNH (Strong Sell)": "#742a2a",
                }
                fig_donut = go.Figure(go.Pie(
                    labels=rec_counts.index.tolist(),
                    values=rec_counts.values.tolist(),
                    hole=0.5,
                    marker_colors=[colors_map.get(r, "#718096") for r in rec_counts.index],
                ))
                fig_donut.update_layout(
                    height=280, margin=dict(l=0, r=0, t=20, b=0),
                    showlegend=True, legend=dict(orientation="v"),
                )
                st.plotly_chart(fig_donut, use_container_width=True)

            # Target price scatter
            with row1_c2:
                st.markdown("#### Target Price theo chuyên gia")
                df_sorted = df[df["target_price"] > 0].sort_values("target_price", ascending=True)
                if not df_sorted.empty:
                    colors_scatter = ["#38a169" if s == "bullish" else ("#e53e3e" if s == "bearish" else "#d69e2e")
                                      for s in df_sorted["sentiment"]]
                    fig_scatter = go.Figure()
                    fig_scatter.add_trace(go.Bar(
                        x=df_sorted["analyst"],
                        y=df_sorted["target_price"],
                        marker_color=colors_scatter,
                        text=[f"{v:,.0f}" for v in df_sorted["target_price"]],
                        textposition="outside",
                    ))
                    from utils.data_fetcher import get_stock_info
                    info = get_stock_info(ticker)
                    curr = info.get("regularMarketPrice") or info.get("currentPrice", 0)
                    if curr:
                        fig_scatter.add_hline(y=curr, line_dash="dash",
                                             line_color="#718096",
                                             annotation_text=f"Giá hiện tại: {curr:,.0f}")
                    fig_scatter.update_layout(
                        height=280, margin=dict(l=0, r=0, t=20, b=0),
                        xaxis_tickangle=-30,
                        plot_bgcolor="white", paper_bgcolor="white",
                    )
                    st.plotly_chart(fig_scatter, use_container_width=True)

            # Sentiment timeline
            if "date" in df.columns:
                st.markdown("---")
                st.markdown("#### Xu hướng khuyến nghị theo thời gian")
                df["date_parsed"] = pd.to_datetime(df["date"])
                df_time = df.sort_values("date_parsed")
                fig_time = go.Figure()
                sentiment_val_map = {"bullish": 1, "neutral": 0, "bearish": -1}
                df_time["sentiment_val"] = df_time["sentiment"].map(sentiment_val_map)
                colors_time = ["#38a169" if s == "bullish" else ("#e53e3e" if s == "bearish" else "#d69e2e")
                               for s in df_time["sentiment"]]
                fig_time.add_trace(go.Scatter(
                    x=df_time["date_parsed"],
                    y=df_time["sentiment_val"],
                    mode="markers+lines",
                    marker=dict(size=12, color=colors_time),
                    line=dict(color="#a0aec0"),
                    text=df_time["analyst"],
                    hovertemplate="%{text}<br>%{x}<extra></extra>",
                ))
                fig_time.add_hline(y=0, line_dash="dot", line_color="#a0aec0")
                fig_time.update_layout(
                    height=220,
                    yaxis=dict(tickvals=[-1, 0, 1], ticktext=["Bearish", "Neutral", "Bullish"], range=[-1.5, 1.5]),
                    margin=dict(l=0, r=0, t=20, b=0),
                    plot_bgcolor="white", paper_bgcolor="white",
                )
                st.plotly_chart(fig_time, use_container_width=True)

    # ─── TAB 3: All Reports List ───
    with tab3:
        reports = st.session_state.get("analyst_reports", [])

        if not reports:
            st.info("Chưa có báo cáo.")
        else:
            st.markdown(f"### Tất cả báo cáo ({len(reports)} báo cáo)")

            # Filter
            sentiment_filter = st.multiselect(
                "Lọc theo sentiment:", ["bullish", "neutral", "bearish"],
                default=["bullish", "neutral", "bearish"]
            )

            filtered = [r for r in reports if r.get("sentiment") in sentiment_filter]

            for r in filtered:
                badge = {
                    "bullish": '<span class="bullish-badge">🟢 BULLISH</span>',
                    "neutral": '<span class="neutral-badge">🟡 NEUTRAL</span>',
                    "bearish": '<span class="bearish-badge">🔴 BEARISH</span>',
                }.get(r.get("sentiment"), "")

                source_icon = "🎥" if r.get("youtube_url") else ("📄" if r.get("has_file") else "✏️")
                target_str = f"🎯 {r['target_price']:,.0f}" if r.get("target_price") else ""
                upside_str = f"({r['upside_pct']:+.1f}%)" if r.get("upside_pct") else ""

                st.markdown(f"""
                <div class="report-card">
                    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px">
                        <strong style="font-size:1rem">{source_icon} {r.get('analyst', '')}</strong>
                        {badge}
                    </div>
                    <div style="font-size:0.85rem; color:#718096; margin-bottom:6px">
                        📅 {r.get('date', '')} · {r.get('horizon', '')} · {target_str} {upside_str}
                    </div>
                    <div style="font-size:0.9rem; color:#4a5568; margin-bottom:6px">
                        <strong>{r.get('recommendation', '')}</strong>
                    </div>
                    <div style="font-size:0.88rem; color:#718096">{r.get('thesis', '')}</div>
                </div>
                """, unsafe_allow_html=True)

                # Expand to see full content / YouTube
                with st.expander(f"📖 Chi tiết — {r.get('analyst', '')}"):
                    if r.get("youtube_url"):
                        # Extract YouTube video ID
                        yt_url = r["youtube_url"]
                        vid_id = None
                        if "v=" in yt_url:
                            vid_id = yt_url.split("v=")[1].split("&")[0]
                        elif "youtu.be/" in yt_url:
                            vid_id = yt_url.split("youtu.be/")[1].split("?")[0]

                        if vid_id:
                            st.markdown(f"""
                            <iframe width="100%" height="315"
                                src="https://www.youtube.com/embed/{vid_id}"
                                frameborder="0" allowfullscreen>
                            </iframe>
                            """, unsafe_allow_html=True)
                        else:
                            st.markdown(f"[🎥 Xem video]({yt_url})")

                    if r.get("source_url") and not r.get("youtube_url"):
                        st.markdown(f"[🔗 Link báo cáo gốc]({r['source_url']})")
                    if r.get("file_name"):
                        st.caption(f"📎 File: {r['file_name']}")
                    if r.get("content"):
                        st.text_area("Nội dung trích xuất:", r["content"][:2000], height=200, disabled=True,
                                     key=f"content_{r['id']}")

                if st.button(f"🗑️ Xóa", key=f"del_{r['id']}"):
                    st.session_state["analyst_reports"] = [x for x in st.session_state["analyst_reports"] if x["id"] != r["id"]]
                    st.rerun()


def _show_sample_charts(ticker: str):
    """Show sample/demo charts when no reports yet."""
    st.caption("(Demo với dữ liệu mẫu — thêm báo cáo thật ở tab '➕ Nhập báo cáo')")

    sample = [
        {"analyst": "SSI Research", "target_price": 80000, "sentiment": "bullish", "recommendation": "Buy"},
        {"analyst": "VNDIRECT", "target_price": 75000, "sentiment": "bullish", "recommendation": "Buy"},
        {"analyst": "HSC", "target_price": 65000, "sentiment": "neutral", "recommendation": "Hold"},
        {"analyst": "MBS", "target_price": 70000, "sentiment": "bullish", "recommendation": "Buy"},
        {"analyst": "Yuanta VN", "target_price": 55000, "sentiment": "bearish", "recommendation": "Sell"},
    ]
    df = pd.DataFrame(sample)

    c1, c2 = st.columns(2)
    with c1:
        rec_counts = df["recommendation"].value_counts()
        fig = go.Figure(go.Pie(
            labels=rec_counts.index.tolist(),
            values=rec_counts.values.tolist(),
            hole=0.5,
            marker_colors=["#38a169", "#38a169", "#d69e2e", "#e53e3e"],
        ))
        fig.update_layout(height=240, title="Phân phối khuyến nghị (mẫu)",
                          margin=dict(l=0, r=0, t=30, b=0))
        st.plotly_chart(fig, use_container_width=True)
    with c2:
        fig2 = go.Figure(go.Bar(
            x=df["analyst"],
            y=df["target_price"],
            marker_color=["#38a169" if s == "bullish" else ("#e53e3e" if s == "bearish" else "#d69e2e")
                          for s in df["sentiment"]],
            text=[f"{v:,}" for v in df["target_price"]],
            textposition="outside",
        ))
        fig2.update_layout(height=240, title="Target Price (mẫu)",
                           margin=dict(l=0, r=0, t=30, b=0),
                           plot_bgcolor="white", paper_bgcolor="white")
        st.plotly_chart(fig2, use_container_width=True)
