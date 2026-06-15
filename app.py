import streamlit as st

st.set_page_config(
    page_title="CFA Stock Analyzer",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%);
        padding: 2rem;
        border-radius: 12px;
        margin-bottom: 1.5rem;
        color: white;
    }
    .main-header h1 { margin: 0; font-size: 2rem; font-weight: 700; }
    .main-header p { margin: 0.5rem 0 0; opacity: 0.8; font-size: 1rem; }
    .metric-card {
        background: white;
        border: 1px solid #e2e8f0;
        border-radius: 10px;
        padding: 1.2rem;
        text-align: center;
        box-shadow: 0 2px 8px rgba(0,0,0,0.06);
    }
    .metric-value { font-size: 1.8rem; font-weight: 700; color: #1a202c; }
    .metric-label { font-size: 0.8rem; color: #718096; margin-top: 4px; text-transform: uppercase; letter-spacing: 0.05em; }
    .metric-change-pos { color: #38a169; font-size: 0.9rem; font-weight: 600; }
    .metric-change-neg { color: #e53e3e; font-size: 0.9rem; font-weight: 600; }
    .section-card {
        background: white;
        border: 1px solid #e2e8f0;
        border-radius: 10px;
        padding: 1.5rem;
        margin-bottom: 1rem;
        box-shadow: 0 2px 8px rgba(0,0,0,0.04);
    }
    .flag-red { color: #e53e3e; font-weight: 600; }
    .flag-green { color: #38a169; font-weight: 600; }
    .flag-yellow { color: #d69e2e; font-weight: 600; }
    .nav-pill {
        display: inline-block;
        padding: 0.4rem 1rem;
        border-radius: 20px;
        font-size: 0.85rem;
        font-weight: 600;
        margin-right: 0.5rem;
        margin-bottom: 0.5rem;
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        background: #f7fafc;
        border-radius: 10px;
        padding: 6px;
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 8px;
        padding: 8px 20px;
        font-weight: 500;
    }
    .report-card {
        border: 1px solid #e2e8f0;
        border-radius: 10px;
        padding: 1rem 1.2rem;
        margin-bottom: 0.8rem;
        background: #fafafa;
        transition: box-shadow 0.2s;
    }
    .report-card:hover { box-shadow: 0 4px 12px rgba(0,0,0,0.08); }
    .bullish-badge { background: #c6f6d5; color: #22543d; padding: 3px 10px; border-radius: 20px; font-size: 0.75rem; font-weight: 600; }
    .bearish-badge { background: #fed7d7; color: #742a2a; padding: 3px 10px; border-radius: 20px; font-size: 0.75rem; font-weight: 600; }
    .neutral-badge { background: #fefcbf; color: #744210; padding: 3px 10px; border-radius: 20px; font-size: 0.75rem; font-weight: 600; }
</style>
""", unsafe_allow_html=True)

# Sidebar navigation
with st.sidebar:
    st.markdown("### 📊 CFA Stock Analyzer")
    st.markdown("---")
    
    ticker = st.text_input("🔍 Nhập mã cổ phiếu", value="VNM", placeholder="VD: VNM, VIC, HPG...").upper().strip()
    
    st.markdown("---")
    
    page = st.radio(
        "Chọn module phân tích",
        [
            "🏠 Tổng quan",
            "📋 BCTC & Chỉ số tài chính",
            "🎯 Phân tích CFA",
            "🔮 Định giá (Valuation)",
            "📰 Báo cáo CTCK & Chuyên gia",
            "⚠️ Rủi ro & Cảnh báo",
        ],
        label_visibility="collapsed"
    )
    
    st.markdown("---")
    st.markdown("**Nguồn dữ liệu**")
    st.caption("• Yahoo Finance / yfinance")
    st.caption("• Tải BCTC thủ công")
    st.caption("• Nhập báo cáo CTCK")
    
    st.markdown("---")
    st.caption("v1.0 · CFA Framework · Vietnam Market")

# Route to pages
if ticker:
    if page == "🏠 Tổng quan":
        from pages.overview import show
        show(ticker)
    elif page == "📋 BCTC & Chỉ số tài chính":
        from pages.financials import show
        show(ticker)
    elif page == "🎯 Phân tích CFA":
        from pages.cfa_analysis import show
        show(ticker)
    elif page == "🔮 Định giá (Valuation)":
        from pages.valuation import show
        show(ticker)
    elif page == "📰 Báo cáo CTCK & Chuyên gia":
        from pages.analyst_reports import show
        show(ticker)
    elif page == "⚠️ Rủi ro & Cảnh báo":
        from pages.risk import show
        show(ticker)
