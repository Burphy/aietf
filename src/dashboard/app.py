"""
Streamlit Dashboard
全視覺化儀錶板：現金水位、持倉、NAV/回撤圖、NASDAQ前十、關注股、歷史報告。
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import json
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from datetime import date

from src.alpaca.account_manager import AccountManager
from src.data.market_data import MarketData
from src.data.nasdaq_top10 import NasdaqTop10
from src.reports.models.report_generator import ReportGenerator

# ──────────────────────────── 頁面設定 ────────────────────────────

st.set_page_config(
    page_title="Alpaca 投資儀錶板",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
.metric-card {
    background: linear-gradient(135deg, #1a237e, #283593);
    color: white; padding: 16px; border-radius: 10px; text-align: center;
}
.positive { color: #4caf50; font-weight: bold; }
.negative { color: #f44336; font-weight: bold; }
.disclaimer {
    background: #fff3e0; padding: 10px; border-radius: 6px;
    border-left: 4px solid #ff9800; font-size: 12px; color: #e65100;
}
</style>
""", unsafe_allow_html=True)

# ──────────────────────────── 初始化 ────────────────────────────

@st.cache_resource
def get_managers():
    am = AccountManager()
    md = MarketData()
    nt = NasdaqTop10()
    rg = ReportGenerator()
    return am, md, nt, rg

try:
    account_manager, market_data, nasdaq_top10, report_gen = get_managers()
    accounts = account_manager.get_all_account_ids()
except Exception as e:
    st.error(f"❌ 初始化失敗：{e}")
    st.stop()

# ──────────────────────────── 側邊欄 ────────────────────────────

with st.sidebar:
    st.title("📊 Alpaca 投資系統")
    st.markdown("---")

    selected_account = st.selectbox("🏦 選擇帳戶", accounts)
    st.markdown("---")

    page = st.radio("📌 頁面", [
        "🏠 總覽",
        "📈 持倉詳情",
        "📉 NAV & 回撤",
        "🏆 NASDAQ 前十",
        "👁 關注股",
        "📋 歷史報告",
    ])

    st.markdown("---")
    if st.button("🔄 重新整理資料"):
        st.cache_data.clear()
        st.rerun()

    st.markdown('<div class="disclaimer">⚠️ 本系統內容僅供資訊參考，不構成投資建議。</div>', unsafe_allow_html=True)

# ──────────────────────────── 資料載入 ────────────────────────────

@st.cache_data(ttl=300)
def load_account_data(account_id):
    client = account_manager.get_client(account_id)
    return {
        "account": client.get_account(),
        "positions": client.get_positions(),
    }

@st.cache_data(ttl=600)
def load_nasdaq_top10():
    return nasdaq_top10.get_top10_with_returns()

@st.cache_data(ttl=300)
def load_watchlist(account_id):
    return account_manager.get_watchlist(account_id)

# ──────────────────────────── 頁面：總覽 ────────────────────────────

if page == "🏠 總覽":
    st.title(f"🏠 帳戶總覽 — {selected_account}")

    with st.spinner("載入帳戶資料..."):
        data = load_account_data(selected_account)
        acc = data["account"]
        positions = data["positions"]

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("💵 現金", f"${float(acc['cash']):,.2f}")
    with col2:
        st.metric("📊 投資組合總值", f"${float(acc['portfolio_value']):,.2f}")
    with col3:
        st.metric("🛒 購買力", f"${float(acc['buying_power']):,.2f}")
    with col4:
        status_color = "🟢" if acc["status"] == "ACTIVE" else "🔴"
        st.metric("帳戶狀態", f"{status_color} {acc['status']}")

    st.markdown("---")
    st.subheader("📋 持倉清單")

    if positions:
        df = pd.DataFrame(positions)
        df["unrealized_pl"] = df["unrealized_pl"].apply(lambda x: f"+${x:,.2f}" if x >= 0 else f"-${abs(x):,.2f}")
        df["unrealized_plpc"] = df["unrealized_plpc"].apply(lambda x: f"+{x*100:.2f}%" if x >= 0 else f"{x*100:.2f}%")
        st.dataframe(
            df[["symbol", "qty", "avg_entry_price", "current_price", "market_value", "unrealized_pl", "unrealized_plpc"]].rename(columns={
                "symbol": "股票", "qty": "股數", "avg_entry_price": "成本",
                "current_price": "現價", "market_value": "市值",
                "unrealized_pl": "未實現損益", "unrealized_plpc": "損益%"
            }),
            use_container_width=True, hide_index=True
        )

        # 持倉圓餅圖
        fig = px.pie(df, values="market_value", names="symbol",
                     title="持倉市值分佈", hole=0.4,
                     color_discrete_sequence=px.colors.qualitative.Set3)
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("目前無持倉")

# ──────────────────────────── 頁面：持倉詳情 ────────────────────────────

elif page == "📈 持倉詳情":
    st.title("📈 持倉績效詳情")

    with st.spinner("載入持倉資料..."):
        data = load_account_data(selected_account)
        positions = data["positions"]

    if not positions:
        st.info("目前無持倉")
    else:
        from src.data.pe_ratio import PERatioCalculator
        pe_calc = PERatioCalculator()
        symbols = [p["symbol"] for p in positions]

        rows = []
        for p in positions:
            symbol = p["symbol"]
            returns = market_data.get_returns(symbol)
            pe = pe_calc.get_pe_ratio(symbol)
            rows.append({
                "股票": symbol,
                "股數": int(float(p["qty"])),
                "成本": f"${float(p['avg_entry_price']):.2f}",
                "現價": f"${float(p['current_price']):.2f}",
                "市值": f"${float(p['market_value']):,.0f}",
                "今日": f"{'+' if returns['1d']>=0 else ''}{returns['1d']}%",
                "本週": f"{'+' if returns['1w']>=0 else ''}{returns['1w']}%",
                "本月": f"{'+' if returns['1m']>=0 else ''}{returns['1m']}%",
                "本益比": pe if pe else "N/A",
            })

        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

        # 報酬率長條圖
        ret_data = [{"symbol": p["symbol"], **market_data.get_returns(p["symbol"])} for p in positions]
        df_ret = pd.DataFrame(ret_data)
        fig = go.Figure()
        for col, name in [("1d", "今日"), ("1w", "本週"), ("1m", "本月")]:
            fig.add_trace(go.Bar(name=name, x=df_ret["symbol"], y=df_ret[col]))
        fig.update_layout(barmode="group", title="各股報酬率比較", yaxis_title="%")
        st.plotly_chart(fig, use_container_width=True)

# ──────────────────────────── 頁面：NAV & 回撤 ────────────────────────────

elif page == "📉 NAV & 回撤":
    st.title("📉 NAV & 回撤分析")
    st.caption("NAV（淨資產價值）= 現金 + 持倉總市值；回撤 = 從歷史高點下跌的幅度")

    available_dates = ReportGenerator.list_available_dates(selected_account)

    if not available_dates:
        st.info("尚無歷史報告資料，請先執行日報生成")
    else:
        reports = []
        for d in available_dates:
            r = ReportGenerator.load_report(selected_account, d)
            if r:
                reports.append(r)

        nav_series = market_data.calculate_nav_series(reports)
        drawdown_series = market_data.calculate_drawdown(nav_series)

        # 基準比對設定
        st.subheader("基準比對")
        show_nasdaq = st.checkbox("顯示 NASDAQ", value=True)
        show_sp500 = st.checkbox("顯示 S&P500", value=True)

        benchmarks = {}
        if show_nasdaq or show_sp500:
            with st.spinner("載入基準資料..."):
                benchmarks = market_data.get_benchmark_returns(period="1y")

        # NAV 折線圖
        fig_nav = go.Figure()
        if not nav_series.empty:
            normalized_nav = (nav_series / nav_series.iloc[0]) * 100
            fig_nav.add_trace(go.Scatter(
                x=normalized_nav.index, y=normalized_nav.values,
                name="我的投組", line=dict(color="#1a237e", width=2)
            ))
        if show_nasdaq and "NASDAQ" in benchmarks:
            b = benchmarks["NASDAQ"]
            b_aligned = b.reindex(nav_series.index, method="nearest") if not nav_series.empty else b
            fig_nav.add_trace(go.Scatter(x=b_aligned.index, y=b_aligned.values, name="NASDAQ",
                                          line=dict(color="#ff9800", width=1.5, dash="dot")))
        if show_sp500 and "SP500" in benchmarks:
            b = benchmarks["SP500"]
            b_aligned = b.reindex(nav_series.index, method="nearest") if not nav_series.empty else b
            fig_nav.add_trace(go.Scatter(x=b_aligned.index, y=b_aligned.values, name="S&P500",
                                          line=dict(color="#4caf50", width=1.5, dash="dot")))

        fig_nav.update_layout(title="NAV 走勢（標準化至100）", yaxis_title="指數值", height=400)
        st.plotly_chart(fig_nav, use_container_width=True)

        # 回撤圖
        if not drawdown_series.empty:
            fig_dd = go.Figure()
            fig_dd.add_trace(go.Scatter(
                x=drawdown_series.index, y=drawdown_series.values,
                fill="tozeroy", name="回撤", line=dict(color="#f44336")
            ))
            fig_dd.update_layout(title="回撤（Drawdown）%", yaxis_title="%", height=300)
            st.plotly_chart(fig_dd, use_container_width=True)
            st.metric("最大回撤", f"{drawdown_series.min():.2f}%")

# ──────────────────────────── 頁面：NASDAQ 前十 ────────────────────────────

elif page == "🏆 NASDAQ 前十":
    st.title("🏆 NASDAQ 市值前十分析")
    st.caption("⚠️ 以下資料僅供參考，不構成投資建議。")

    with st.spinner("載入 NASDAQ 前十資料..."):
        top10 = load_nasdaq_top10()

    df = pd.DataFrame(top10)

    # 排名表
    st.subheader("排名表")
    display_df = df[["rank", "symbol", "market_cap_b", "current_price",
                      "daily_change_pct", "return_1d_pct", "return_1w_pct", "return_1m_pct"]].copy()
    display_df.columns = ["排名", "股票", "市值(B)", "現價", "今日%", "1日%", "1週%", "1月%"]
    st.dataframe(display_df, use_container_width=True, hide_index=True)

    # 市值長條圖
    fig = px.bar(df, x="symbol", y="market_cap_b", color="daily_change_pct",
                 color_continuous_scale=["red", "white", "green"],
                 title="NASDAQ 前十市值（十億美元）",
                 labels={"market_cap_b": "市值(B USD)", "symbol": "股票", "daily_change_pct": "今日%"})
    fig.update_layout(height=400)
    st.plotly_chart(fig, use_container_width=True)

    # 報酬率雷達圖
    fig2 = go.Figure()
    for _, row in df.iterrows():
        fig2.add_trace(go.Bar(
            name=row["symbol"],
            x=["今日", "本週", "本月"],
            y=[row.get("return_1d_pct", 0), row.get("return_1w_pct", 0), row.get("return_1m_pct", 0)],
        ))
    fig2.update_layout(barmode="group", title="前十檔報酬率比較", height=400)
    st.plotly_chart(fig2, use_container_width=True)

# ──────────────────────────── 頁面：關注股 ────────────────────────────

elif page == "👁 關注股":
    st.title("👁 我的關注股")
    st.caption("三大類別關注股即時行情")

    watchlist = load_watchlist(selected_account)

    if not watchlist:
        st.info("尚未設定關注股，請在 accounts/accounts.json 中設定 watchlist")
    else:
        for category, symbols in watchlist.items():
            st.subheader(f"📁 {category}")
            cols = st.columns(min(len(symbols), 5))
            for i, symbol in enumerate(symbols):
                with cols[i % 5]:
                    price = market_data.get_current_price(symbol)
                    returns = market_data.get_returns(symbol)
                    delta = f"{'+' if returns['1d']>=0 else ''}{returns['1d']}%"
                    st.metric(symbol, f"${price:.2f}" if price else "N/A", delta)
            st.markdown("---")

# ──────────────────────────── 頁面：歷史報告 ────────────────────────────

elif page == "📋 歷史報告":
    st.title("📋 歷史報告查詢")

    available_dates = ReportGenerator.list_available_dates(selected_account)

    if not available_dates:
        st.info("尚無歷史報告，請先執行日報生成")
    else:
        selected_date = st.selectbox("選擇日期", available_dates)
        report = ReportGenerator.load_report(selected_account, selected_date)

        if report:
            st.subheader(f"📊 {selected_date} 報告")

            col1, col2, col3 = st.columns(3)
            s = report.get("summary", {})
            with col1:
                st.metric("現金", f"${s.get('cash', 0):,.0f}")
            with col2:
                st.metric("投組總值", f"${s.get('portfolio_value', 0):,.0f}")
            with col3:
                pnl = s.get("daily_pnl", 0)
                pnl_pct = s.get("daily_pnl_pct", 0)
                st.metric("當日盈虧", f"${pnl:,.0f}", f"{'+' if pnl_pct>=0 else ''}{pnl_pct}%")

            st.subheader("持倉")
            if report.get("holdings"):
                st.dataframe(pd.DataFrame(report["holdings"]), use_container_width=True)

            st.subheader("📄 原始 JSON")
            with st.expander("查看完整報告 JSON"):
                st.json(report)

# 底部免責聲明
st.markdown("---")
st.markdown('<div class="disclaimer">⚠️ 本系統所有內容僅供資訊整理與研究參考，不構成任何投資建議。投資有風險，請自行評估。</div>', unsafe_allow_html=True)
