import yfinance as yf
import pandas as pd
import numpy as np
import streamlit as st
from datetime import datetime, timedelta


@st.cache_data(ttl=3600)
def get_stock_info(ticker: str) -> dict:
    """Fetch basic stock info from Yahoo Finance."""
    try:
        # Try VN suffix first for Vietnam stocks
        stock = yf.Ticker(ticker + ".VN")
        info = stock.info
        if not info.get("regularMarketPrice"):
            stock = yf.Ticker(ticker)
            info = stock.info
        return info
    except Exception:
        try:
            stock = yf.Ticker(ticker)
            return stock.info
        except Exception:
            return {}


@st.cache_data(ttl=3600)
def get_price_history(ticker: str, period: str = "2y") -> pd.DataFrame:
    """Fetch historical price data."""
    try:
        stock = yf.Ticker(ticker + ".VN")
        df = stock.history(period=period)
        if df.empty:
            stock = yf.Ticker(ticker)
            df = stock.history(period=period)
        return df
    except Exception:
        return pd.DataFrame()


@st.cache_data(ttl=3600)
def get_financials(ticker: str) -> dict:
    """Fetch financial statements."""
    try:
        stock = yf.Ticker(ticker + ".VN")
        result = {
            "income_stmt": stock.financials,
            "balance_sheet": stock.balance_sheet,
            "cash_flow": stock.cashflow,
            "quarterly_income": stock.quarterly_financials,
        }
        # Fallback to non-VN if empty
        if result["income_stmt"].empty:
            stock = yf.Ticker(ticker)
            result = {
                "income_stmt": stock.financials,
                "balance_sheet": stock.balance_sheet,
                "cash_flow": stock.cashflow,
                "quarterly_income": stock.quarterly_financials,
            }
        return result
    except Exception:
        return {
            "income_stmt": pd.DataFrame(),
            "balance_sheet": pd.DataFrame(),
            "cash_flow": pd.DataFrame(),
            "quarterly_income": pd.DataFrame(),
        }


def calculate_ratios(financials: dict, info: dict) -> dict:
    """Calculate key financial ratios from statements."""
    ratios = {}
    try:
        IS = financials["income_stmt"]
        BS = financials["balance_sheet"]
        CF = financials["cash_flow"]

        if IS.empty or BS.empty:
            return ratios

        # Get most recent year columns
        years = IS.columns.tolist()
        if not years:
            return ratios

        y0 = years[0]  # Most recent
        y1 = years[1] if len(years) > 1 else y0

        def safe_get(df, key, col):
            try:
                return float(df.loc[key, col])
            except Exception:
                return None

        revenue = safe_get(IS, "Total Revenue", y0)
        gross_profit = safe_get(IS, "Gross Profit", y0)
        ebit = safe_get(IS, "EBIT", y0)
        ebitda = safe_get(IS, "EBITDA", y0)
        net_income = safe_get(IS, "Net Income", y0)
        interest_exp = safe_get(IS, "Interest Expense", y0)

        total_assets = safe_get(BS, "Total Assets", y0)
        total_equity = safe_get(BS, "Stockholders Equity", y0)
        total_debt = safe_get(BS, "Total Debt", y0)
        current_assets = safe_get(BS, "Current Assets", y0)
        current_liabilities = safe_get(BS, "Current Liabilities", y0)
        cash = safe_get(BS, "Cash And Cash Equivalents", y0)
        inventory = safe_get(BS, "Inventory", y0)
        receivables = safe_get(BS, "Accounts Receivable", y0)

        ocf = safe_get(CF, "Operating Cash Flow", y0)
        capex = safe_get(CF, "Capital Expenditure", y0)

        # Profitability
        if revenue and gross_profit:
            ratios["gross_margin"] = gross_profit / revenue * 100
        if revenue and ebit:
            ratios["ebit_margin"] = ebit / revenue * 100
        if revenue and ebitda:
            ratios["ebitda_margin"] = ebitda / revenue * 100
        if revenue and net_income:
            ratios["net_margin"] = net_income / revenue * 100

        # Returns
        if net_income and total_equity and total_equity > 0:
            ratios["roe"] = net_income / total_equity * 100
        if net_income and total_assets and total_assets > 0:
            ratios["roa"] = net_income / total_assets * 100

        # Leverage
        if total_debt and ebitda and ebitda > 0:
            ratios["debt_ebitda"] = total_debt / ebitda
        if ebit and interest_exp and interest_exp and abs(interest_exp) > 0:
            ratios["interest_coverage"] = ebit / abs(interest_exp)
        if total_debt and total_equity and total_equity > 0:
            ratios["debt_equity"] = total_debt / total_equity

        # Liquidity
        if current_assets and current_liabilities and current_liabilities > 0:
            ratios["current_ratio"] = current_assets / current_liabilities
            if inventory:
                ratios["quick_ratio"] = (current_assets - inventory) / current_liabilities

        # Working capital / efficiency
        if receivables and revenue and revenue > 0:
            ratios["dso"] = receivables / revenue * 365
        if inventory and safe_get(IS, "Cost Of Revenue", y0):
            cogs = safe_get(IS, "Cost Of Revenue", y0)
            if cogs and cogs > 0:
                ratios["dio"] = inventory / cogs * 365

        # Cash generation
        if ocf and net_income and net_income > 0:
            ratios["cash_conversion"] = ocf / net_income
        if ocf and capex:
            ratios["fcf"] = ocf + capex  # capex is negative
        if ocf and total_debt and total_debt > 0:
            ratios["cfo_debt"] = ocf / total_debt

        # Market multiples from info
        for key in ["trailingPE", "forwardPE", "priceToBook", "priceToSalesTrailingTwelveMonths",
                    "enterpriseToEbitda", "enterpriseToRevenue"]:
            val = info.get(key)
            if val and val not in [None, "N/A", float("inf"), float("-inf")]:
                ratios[key] = val

        ratios["_revenue"] = revenue
        ratios["_net_income"] = net_income
        ratios["_ebitda"] = ebitda
        ratios["_total_assets"] = total_assets
        ratios["_total_equity"] = total_equity
        ratios["_total_debt"] = total_debt
        ratios["_ocf"] = ocf

    except Exception as e:
        pass
    return ratios


def dupont_analysis(financials: dict) -> dict:
    """3-factor DuPont decomposition."""
    result = {}
    try:
        IS = financials["income_stmt"]
        BS = financials["balance_sheet"]
        years = IS.columns.tolist()[:4]

        def sg(df, key, col):
            try:
                return float(df.loc[key, col])
            except Exception:
                return None

        records = []
        for y in years:
            revenue = sg(IS, "Total Revenue", y)
            net_income = sg(IS, "Net Income", y)
            total_assets = sg(BS, "Total Assets", y)
            total_equity = sg(BS, "Stockholders Equity", y)

            row = {"year": str(y)[:4]}
            if revenue and net_income:
                row["net_margin"] = net_income / revenue * 100
            else:
                row["net_margin"] = None
            if revenue and total_assets and total_assets > 0:
                row["asset_turnover"] = revenue / total_assets
            else:
                row["asset_turnover"] = None
            if total_assets and total_equity and total_equity > 0:
                row["leverage"] = total_assets / total_equity
            else:
                row["leverage"] = None
            if row["net_margin"] and row["asset_turnover"] and row["leverage"]:
                row["roe"] = row["net_margin"] / 100 * row["asset_turnover"] * row["leverage"] * 100
            else:
                row["roe"] = None
            records.append(row)

        result["dupont"] = records
    except Exception:
        pass
    return result


def altman_z_score(financials: dict, market_cap: float = None) -> dict:
    """Calculate Altman Z''-Score (for non-manufacturing / services)."""
    result = {}
    try:
        IS = financials["income_stmt"]
        BS = financials["balance_sheet"]
        if IS.empty or BS.empty:
            return result

        y0 = IS.columns[0]

        def sg(df, key, col):
            try:
                return float(df.loc[key, col])
            except Exception:
                return None

        total_assets = sg(BS, "Total Assets", y0)
        current_assets = sg(BS, "Current Assets", y0)
        current_liabilities = sg(BS, "Current Liabilities", y0)
        retained_earnings = sg(BS, "Retained Earnings", y0)
        ebit = sg(IS, "EBIT", y0)
        total_equity = sg(BS, "Stockholders Equity", y0)
        total_liabilities = sg(BS, "Total Liabilities Net Minority Interest", y0)
        revenue = sg(IS, "Total Revenue", y0)

        if not all([total_assets, current_assets, current_liabilities, total_assets > 0]):
            return result

        X1 = (current_assets - current_liabilities) / total_assets if total_assets else None
        X2 = retained_earnings / total_assets if (retained_earnings and total_assets) else None
        X3 = ebit / total_assets if (ebit and total_assets) else None
        X4 = total_equity / total_liabilities if (total_equity and total_liabilities and total_liabilities > 0) else None

        if not all([X1 is not None, X2 is not None, X3 is not None, X4 is not None]):
            return result

        # Z'' Score (Altman 1995 - for non-manufacturing)
        z_score = 6.56 * X1 + 3.26 * X2 + 6.72 * X3 + 1.05 * X4

        if z_score > 2.6:
            zone = "Safe Zone 🟢"
            zone_color = "green"
        elif z_score > 1.1:
            zone = "Grey Zone 🟡"
            zone_color = "orange"
        else:
            zone = "Distress Zone 🔴"
            zone_color = "red"

        result = {
            "z_score": round(z_score, 2),
            "zone": zone,
            "zone_color": zone_color,
            "X1": round(X1, 3),
            "X2": round(X2, 3) if X2 else None,
            "X3": round(X3, 3) if X3 else None,
            "X4": round(X4, 3) if X4 else None,
        }
    except Exception:
        pass
    return result
