# 📊 CFA Stock Analyzer

> Bộ công cụ phân tích cổ phiếu niêm yết theo chuẩn CFA — BCTC, Định giá, Báo cáo CTCK

[![Streamlit App](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://share.streamlit.io)

---

## 🔑 Tính năng chính

| Module | Nội dung |
|--------|----------|
| 🏠 **Tổng quan** | Giá, biểu đồ candlestick, MA20/50, thông tin doanh nghiệp |
| 📋 **BCTC & Chỉ số** | IS / BS / CF đầy đủ · DuPont phân rã · Margin trend chart |
| 🎯 **Phân tích CFA** | Quality Score (8 chỉ số) · Altman Z-Score · Beneish M-Score · Red/Green Flags |
| 🔮 **Định giá** | DCF 10 năm · Sensitivity table · Comparable Multiples · Bull/Base/Bear |
| 📰 **Báo cáo CTCK** | Upload PDF/Word/YouTube · Consensus chart · Target price comparison · Sentiment timeline |
| ⚠️ **Rủi ro** | Risk Matrix · Rolling Volatility · VaR/CVaR · Monte Carlo simulation |

---

## 🚀 Chạy local

```bash
# 1. Clone repo
git clone https://github.com/YOUR_USERNAME/stock-analyzer.git
cd stock-analyzer

# 2. Tạo virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 3. Cài dependencies
pip install -r requirements.txt

# 4. Chạy app
streamlit run app.py
```

Mở trình duyệt: `http://localhost:8501`

---

## ☁️ Deploy lên Streamlit Cloud (miễn phí)

### Bước 1: Push lên GitHub

```bash
git init
git add .
git commit -m "Initial commit: CFA Stock Analyzer"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/stock-analyzer.git
git push -u origin main
```

### Bước 2: Deploy trên Streamlit Cloud

1. Truy cập [share.streamlit.io](https://share.streamlit.io)
2. Đăng nhập bằng GitHub
3. Click **"New app"**
4. Chọn repo `stock-analyzer`, branch `main`, file `app.py`
5. Click **Deploy** → Chờ ~2-3 phút
6. URL sẽ là: `https://YOUR_USERNAME-stock-analyzer-app-XXXXX.streamlit.app`

---

## 📁 Cấu trúc dự án

```
stock-analyzer/
├── app.py                      # Entry point chính
├── requirements.txt            # Dependencies
├── .streamlit/
│   └── config.toml             # Theme & server config
├── pages/
│   ├── overview.py             # Module: Tổng quan
│   ├── financials.py           # Module: BCTC & Chỉ số
│   ├── cfa_analysis.py         # Module: Phân tích CFA
│   ├── valuation.py            # Module: Định giá
│   ├── analyst_reports.py      # Module: Báo cáo CTCK
│   └── risk.py                 # Module: Rủi ro
└── utils/
    └── data_fetcher.py         # Data layer: yfinance, ratios, DuPont, Altman
```

---

## 📊 Sử dụng

### Phân tích cổ phiếu

1. Nhập mã cổ phiếu vào sidebar (VD: `VNM`, `VIC`, `HPG`, `AAPL`)
2. Chọn module cần phân tích
3. Dữ liệu tự động tải từ Yahoo Finance

> **Lưu ý cổ phiếu Việt Nam**: Một số mã VN có thể cần thêm `.VN` suffix (ví dụ `VNM.VN`). App tự động thử cả hai.

### Thêm báo cáo CTCK

Module **📰 Báo cáo CTCK** hỗ trợ 3 cách nhập:

- **Nhập tay**: Điền form thông tin + luận điểm
- **Upload file**: PDF báo cáo research, file Word
- **YouTube**: Paste link video phân tích (embed tự động)

---

## 🔧 Framework & Chỉ số

### CFA Quality Score (8 tiêu chí)
| Tiêu chí | Ngưỡng tốt | Trọng số |
|----------|-----------|---------|
| ROE | > 15% | 10 |
| Net Margin | > 10% | 10 |
| EBITDA Margin | > 20% | 10 |
| Interest Coverage | > 5x | 10 |
| Current Ratio | > 1.5x | 10 |
| Cash Conversion | > 0.8x | 10 |
| Debt/EBITDA (nghịch) | < 2x | 10 |
| CFO/Debt | > 0.2x | 10 |

### Altman Z''-Score
`Z'' = 6.56·X1 + 3.26·X2 + 6.72·X3 + 1.05·X4`
- Z'' > 2.6: 🟢 Safe
- 1.1 – 2.6: 🟡 Grey
- < 1.1: 🔴 Distress

### Beneish M-Score
Phát hiện thao túng BCTC qua 8 biến số. M > -1.78 → High risk.

---

## ⚠️ Disclaimer

Công cụ này **chỉ phục vụ mục đích nghiên cứu và học tập**. Không phải lời khuyên đầu tư tài chính. Luôn tự thẩm định và tham khảo chuyên gia trước khi đưa ra quyết định đầu tư.

---

## 📝 License

MIT License. Tự do sử dụng và chỉnh sửa.
