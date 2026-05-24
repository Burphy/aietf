"""
Streamlit Dashboard — 雲端就緒版
完全不依賴本機環境：
  · 憑證由 Settings 統一取得（st.secrets / env var）
  · 路徑由 find_repo_root() 統一解析
  · 即時資料來自 Alpaca API（雲端）
  · 歷史報告來自 reports/history/（由 GitHub Actions commit）
  · 所有錯誤有友善降級顯示，不中斷頁面
"""
import sys
from pathlib import Path

# 確保 repo root 在 sys.path（相容 Streamlit Cloud）
_repo_root = Path(__file__).resolve().parent.parent.parent
if str(_repo_root) not in sys.path:
    sys.path.insert(0, str(_repo_root))

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px

from src.config.settings import Settings

# ──────────────────────────── 頁面設定 ────────────────────────────

st.set_page_config(
    page_title="Alpaca 投資儀錶板",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
.stMetric label { font-size: 13px; }
.positive { color: #2e7d32; font-weight: bold; }
.negative { color: #c62828; font-weight: bold; }
.disclaimer {
    background: #fff3e0; padding: 10px 14px; border-radius: 6px;
    border-left: 4px solid #ff9800; font-size: 12px; color: #e65100;
}
.setup-box {
    background: #e3f2fd; padding: 16px; border-radius: 8px;
    border-left: 4px solid #1976d2; margin: 12px 0;
}
</style>
""", unsafe_allow_html=True)

# ──────────────────────────── 初始化（含錯誤處理）────────────────────────────

@st.cache_resource(show_spinner="連線中...")
def init_managers():
    """初始化各管理器，失敗時返回 None 而不崩潰"""
    from src.alpaca.account_manager import AccountManager
    from src.data.market_data import MarketData
    from src.data.nasdaq_top10 import NasdaqTop10
    return AccountManager(), MarketData(), NasdaqTop10()


def safe_init():
    """安全初始化，顯示友善設定引導"""
    try:
        return init_managers()
    except FileNotFoundError as e:
        st.error(f"📁 找不到設定檔：{e}")
        st.stop()
    except Exception as e:
        st.warning(f"⚠️ 初始化失敗：{e}")
        _show_setup_guide()
        st.stop()


def _show_setup_guide():
    st.markdown("### 🔧 尚未設定 API 憑證")
    st.markdown('<div class="setup-box">', unsafe_allow_html=True)
    st.markdown("""
**Streamlit Community Cloud 設定步驟：**
1. 前往你的 App → 右上角 ⋮ → **Settings > Secrets**
2. 貼入以下格式：

```toml
[accounts.burphy_paper]
api_key    = "你的 Alpaca API Key"
secret_key = "你的 Alpaca Secret Key"

EMAIL_SENDER    = "your@gmail.com"
EMAIL_PASSWORD  = "your_app_password"
EMAIL_RECIPIENT = "your@gmail.com"
```

**本機測試：**
複製 `.streamlit/secrets.toml.example` 為 `.streamlit/secrets.toml` 並填入真實值。
    """)
    st.markdown('</div>', unsafe_allow_html=True)


account_manager, market_data, nasdaq_top10 = safe_init()
accounts = account_manager.get_all_account_ids()

if not accounts:
    st.error("❌ 沒有可用帳戶，請確認 API 憑證已正確設定")
    _show_setup_guide()
    st.stop()

# ──────────────────────────── 側邊欄 ────────────────────────────

with st.sidebar:
    st.title("📊 Alpaca 投資系統")
    st.caption("全自動美股監控儀錶板")
    st.markdown("---")

    selected_account = st.selectbox("🏦 帳戶", accounts,
                                    format_func=lambda x: account_manager.get_config(x).get("name", x))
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
    if st.button("🔄 重新整理", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

    st.markdown("---")
    st.markdown(f"**帳戶模式：** {'🟡 Paper' if account_manager.get_config(selected_account).get('paper') else '🔴 Live'}")
    st.markdown('<div class="disclaimer">⚠️ 僅供參考，不構成投資建議</div>', unsafe_allow_html=True)

# ──────────────────────────── 資料快取函式 ────────────────────────────

@st.cache_data(ttl=180, show_spinner=False)
def load_account_data(account_id: str) -> dict:
    """快取 3 分鐘，避免頻繁 API 呼叫"""
    client = account_manager.get_client(account_id)
    return {
        "account": client.get_account(),
        "positions": client.get_positions(),
    }


@st.cache_data(ttl=600, show_spinner=False)
def load_nasdaq_top10():
    """快取 10 分鐘"""
    return nasdaq_top10.get_top10_with_returns()


@st.cache_data(ttl=180, show_spinner=False)
def load_watchlist_prices(account_id: str) -> dict:
    """取得關注股即時行情，快取 3 分鐘"""
    watchlist = account_manager.get_watchlist(account_id)
    result = {}
    for category, symbols in watchlist.items():
        items = []
        for symbol in symbols:
            try:
                price = market_data.get_current_price(symbol)
                returns = market_data.get_returns(symbol)
                items.append({"symbol": symbol, "price": price, **returns})
            except Exception:
                items.append({"symbol": symbol, "price": None, "1d": 0, "1w": 0, "1m": 0})
        result[category] = items
    return result


@st.cache_data(ttl=60, show_spinner=False)
def load_stock_returns(symbol: str) -> dict:
    return market_data.get_returns(symbol)


def safe_load_account(account_id: str):
    """安全載入帳戶資料，API 失敗時顯示友善訊息"""
    try:
        return load_account_data(account_id)
    except Exception as e:
        st.error(f"❌ 無法連線 Alpaca API：{e}")
        st.info("請確認 API 憑證正確，且 Alpaca 帳戶狀態正常。")
        st.stop()

# ──────────────────────────── 頁面：總覽 ────────────────────────────

if page == "🏠 總覽":
    st.title("🏠 帳戶總覽")

    with st.spinner("載入帳戶資料..."):
        data = safe_load_account(selected_account)

    acc = data["account"]
    positions = data["positions"]

    # KPI 卡片
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("💵 現金", f"${float(acc['cash']):,.2f}")
    with col2:
        st.metric("📊 投組總值", f"${float(acc['portfolio_value']):,.2f}")
    with col3:
        st.metric("🛒 購買力", f"${float(acc['buying_power']):,.2f}")
    with col4:
        status_icon = "🟢" if acc["status"] == "ACTIVE" else "🔴"
        st.metric("帳戶狀態", f"{status_icon} {acc['status']}")

    st.markdown("---")

    col_left, col_right = st.columns([3, 2])

    with col_left:
        st.subheader("📋 持倉清單")
        if positions:
            rows = []
            for p in positions:
                pnl = float(p["unrealized_pl"])
                pnl_pct = float(p["unrealized_plpc"]) * 100
                rows.append({
                    "股票": p["symbol"],
                    "股數": int(float(p["qty"])),
                    "成本": f"${float(p['avg_entry_price']):.2f}",
                    "現價": f"${float(p['current_price']):.2f}",
                    "市值": f"${float(p['market_value']):,.0f}",
                    "未實現損益": f"{'▲' if pnl>=0 else '▼'}${abs(pnl):,.2f}",
                    "損益 %": f"{'+' if pnl_pct>=0 else ''}{pnl_pct:.2f}%",
                })
            st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
        else:
            st.info("目前無持倉")

    with col_right:
        st.subheader("📊 持倉分佈")
        if positions:
            fig = px.pie(
                pd.DataFrame(positions),
                values="market_value", names="symbol",
                hole=0.45,
                color_discrete_sequence=px.colors.qualitative.Set3,
            )
            fig.update_layout(margin=dict(t=0, b=0, l=0, r=0), height=280,
                              showlegend=True, legend=dict(orientation="h", y=-0.1))
            st.plotly_chart(fig, use_container_width=True)

# ──────────────────────────── 頁面：持倉詳情 ────────────────────────────

elif page == "📈 持倉詳情":
    st.title("📈 持倉績效詳情")

    with st.spinner("載入資料..."):
        data = safe_load_account(selected_account)
        positions = data["positions"]

    if not positions:
        st.info("目前無持倉")
    else:
        from src.data.pe_ratio import PERatioCalculator
        pe_calc = PERatioCalculator()

        with st.spinner("計算報酬率與本益比..."):
            rows = []
            for p in positions:
                symbol = p["symbol"]
                ret = load_stock_returns(symbol)
                try:
                    pe = pe_calc.get_pe_ratio(symbol)
                    pe_eval = pe_calc.evaluate_pe(pe)
                except Exception:
                    pe, pe_eval = None, "N/A"

                rows.append({
                    "股票": symbol,
                    "股數": int(float(p["qty"])),
                    "成本": float(p["avg_entry_price"]),
                    "現價": float(p["current_price"]),
                    "市值": float(p["market_value"]),
                    "今日 %": ret["1d"],
                    "本週 %": ret["1w"],
                    "本月 %": ret["1m"],
                    "本益比": pe if pe else "N/A",
                    "PE 評估": pe_eval,
                })

        df = pd.DataFrame(rows)
        st.dataframe(df, use_container_width=True, hide_index=True)

        # 報酬率分組長條圖
        st.subheader("📊 各股報酬率比較")
        fig = go.Figure()
        colors = {"今日 %": "#3f51b5", "本週 %": "#ff9800", "本月 %": "#4caf50"}
        for col, color in colors.items():
            fig.add_trace(go.Bar(name=col.replace(" %", ""), x=df["股票"], y=df[col],
                                 marker_color=color))
        fig.update_layout(barmode="group", yaxis_title="%", height=380,
                          legend=dict(orientation="h", y=1.1))
        st.plotly_chart(fig, use_container_width=True)

# ──────────────────────────── 頁面：NAV & 回撤 ────────────────────────────

elif page == "📉 NAV & 回撤":
    st.title("📉 NAV & 回撤分析")
    st.caption("NAV = 現金 + 持倉總市值 ｜ 回撤 = 從歷史高點下跌幅度（數值越小風險越高）")

    from src.reports.models.report_generator import ReportGenerator

    available_dates = ReportGenerator.list_available_dates(selected_account)

    if not available_dates:
        st.info("📭 尚無歷史報告。每日 UTC 22:00 GitHub Actions 會自動生成並 commit。")
        st.markdown("""
        **手動觸發方式：**
        前往 GitHub Repo → Actions → `Daily Report & Email` → `Run workflow`
        """)
    else:
        reports = []
        for d in available_dates:
            r = ReportGenerator.load_report(selected_account, d)
            if r:
                reports.append(r)

        nav_series = market_data.calculate_nav_series(reports)
        drawdown_series = market_data.calculate_drawdown(nav_series)

        # 基準選項
        st.subheader("📈 NAV 走勢")
        col1, col2 = st.columns(2)
        with col1:
            show_nasdaq = st.checkbox("顯示 NASDAQ", value=True)
        with col2:
            show_sp500 = st.checkbox("顯示 S&P500", value=True)

        fig_nav = go.Figure()
        if not nav_series.empty:
            norm = (nav_series / nav_series.iloc[0]) * 100
            fig_nav.add_trace(go.Scatter(x=norm.index, y=norm.values,
                                          name="我的投組", line=dict(color="#1a237e", width=2.5)))

        if show_nasdaq or show_sp500:
            with st.spinner("載入基準指數資料..."):
                benchmarks = market_data.get_benchmark_returns(period="1y")
            if show_nasdaq and "NASDAQ" in benchmarks:
                b = benchmarks["NASDAQ"]
                fig_nav.add_trace(go.Scatter(x=b.index, y=b.values, name="NASDAQ",
                                              line=dict(color="#ff9800", width=1.5, dash="dot")))
            if show_sp500 and "SP500" in benchmarks:
                b = benchmarks["SP500"]
                fig_nav.add_trace(go.Scatter(x=b.index, y=b.values, name="S&P500",
                                              line=dict(color="#4caf50", width=1.5, dash="dot")))

        fig_nav.update_layout(yaxis_title="指數（起點=100）", height=420,
                               legend=dict(orientation="h", y=1.05),
                               hovermode="x unified")
        st.plotly_chart(fig_nav, use_container_width=True)

        # 回撤圖
        st.subheader("📉 回撤（Drawdown）")
        if not drawdown_series.empty:
            fig_dd = go.Figure()
            fig_dd.add_trace(go.Scatter(
                x=drawdown_series.index, y=drawdown_series.values,
                fill="tozeroy", name="回撤",
                line=dict(color="#f44336"), fillcolor="rgba(244,67,54,0.15)"
            ))
            fig_dd.update_layout(yaxis_title="%", height=280, hovermode="x unified")
            st.plotly_chart(fig_dd, use_container_width=True)

            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("最大回撤", f"{drawdown_series.min():.2f}%")
            with col2:
                st.metric("目前回撤", f"{drawdown_series.iloc[-1]:.2f}%")
            with col3:
                st.metric("歷史資料天數", f"{len(nav_series)} 天")

# ──────────────────────────── 頁面：NASDAQ 前十 ────────────────────────────

elif page == "🏆 NASDAQ 前十":
    st.title("🏆 NASDAQ 市值前十分析")
    st.caption("⚠️ 以下資料僅供參考，不構成投資建議。市值排名每日更新。")

    with st.spinner("載入 NASDAQ 前十資料（約需 30 秒）..."):
        try:
            top10 = load_nasdaq_top10()
        except Exception as e:
            st.error(f"❌ 無法取得 NASDAQ 資料：{e}")
            st.stop()

    df = pd.DataFrame(top10)

    # 排名表
    st.subheader("📋 排名表")
    display_cols = {
        "rank": "排名", "symbol": "股票", "market_cap_b": "市值 (B$)",
        "current_price": "現價", "daily_change_pct": "今日 %",
        "return_1w_pct": "本週 %", "return_1m_pct": "本月 %",
    }
    avail = {k: v for k, v in display_cols.items() if k in df.columns}
    st.dataframe(df[list(avail.keys())].rename(columns=avail),
                 use_container_width=True, hide_index=True)

    col_left, col_right = st.columns(2)

    with col_left:
        # 市值長條圖
        if "market_cap_b" in df.columns and "daily_change_pct" in df.columns:
            fig = px.bar(df, x="symbol", y="market_cap_b",
                         color="daily_change_pct",
                         color_continuous_scale=["#f44336", "#e0e0e0", "#4caf50"],
                         title="市值（十億美元）",
                         labels={"market_cap_b": "市值 (B$)", "symbol": "股票",
                                 "daily_change_pct": "今日 %"})
            fig.update_layout(height=360, coloraxis_showscale=False)
            st.plotly_chart(fig, use_container_width=True)

    with col_right:
        # 報酬率比較
        ret_cols = [c for c in ["return_1d_pct", "return_1w_pct", "return_1m_pct"] if c in df.columns]
        if ret_cols:
            fig2 = go.Figure()
            names = {"return_1d_pct": "今日", "return_1w_pct": "本週", "return_1m_pct": "本月"}
            colors2 = {"return_1d_pct": "#3f51b5", "return_1w_pct": "#ff9800", "return_1m_pct": "#4caf50"}
            for col in ret_cols:
                fig2.add_trace(go.Bar(name=names[col], x=df["symbol"], y=df[col],
                                       marker_color=colors2[col]))
            fig2.update_layout(barmode="group", title="報酬率比較 %", height=360,
                               legend=dict(orientation="h", y=1.1))
            st.plotly_chart(fig2, use_container_width=True)

# ──────────────────────────── 頁面：關注股 ────────────────────────────

elif page == "👁 關注股":
    st.title("👁 我的關注股")

    watchlist = account_manager.get_watchlist(selected_account)
    if not watchlist:
        st.info("尚未設定關注股，請在 `accounts/accounts.json` 中設定 `watchlist` 欄位")
    else:
        with st.spinner("取得關注股行情..."):
            watchlist_data = load_watchlist_prices(selected_account)

        for category, items in watchlist_data.items():
            st.subheader(f"📁 {category}")
            n = len(items)
            cols = st.columns(min(n, 5))
            for i, item in enumerate(items):
                with cols[i % 5]:
                    price = item.get("price")
                    delta_val = item.get("1d", 0)
                    delta_str = f"{'+' if delta_val >= 0 else ''}{delta_val}%"
                    st.metric(
                        label=item["symbol"],
                        value=f"${price:.2f}" if price else "N/A",
                        delta=delta_str,
                    )
            # 迷你折線圖（週報酬橫向比較）
            if items:
                fig = go.Figure()
                syms = [it["symbol"] for it in items]
                w_rets = [it.get("1w", 0) for it in items]
                m_rets = [it.get("1m", 0) for it in items]
                fig.add_trace(go.Bar(name="本週", x=syms, y=w_rets, marker_color="#3f51b5"))
                fig.add_trace(go.Bar(name="本月", x=syms, y=m_rets, marker_color="#4caf50"))
                fig.update_layout(barmode="group", height=220, margin=dict(t=10, b=10),
                                  legend=dict(orientation="h", y=1.1),
                                  yaxis_title="%")
                st.plotly_chart(fig, use_container_width=True)
            st.markdown("---")

# ──────────────────────────── 頁面：歷史報告 ────────────────────────────

elif page == "📋 歷史報告":
    st.title("📋 歷史報告查詢")
    st.caption("每日報告由 GitHub Actions 自動生成並儲存至 reports/history/")

    from src.reports.models.report_generator import ReportGenerator

    available_dates = ReportGenerator.list_available_dates(selected_account)

    if not available_dates:
        st.info("📭 尚無歷史報告")
    else:
        selected_date = st.selectbox("📅 選擇日期", available_dates)
        report = ReportGenerator.load_report(selected_account, selected_date)

        if report:
            s = report.get("summary", {})
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("現金", f"${s.get('cash', 0):,.0f}")
            with col2:
                st.metric("投組總值", f"${s.get('portfolio_value', 0):,.0f}")
            with col3:
                pnl = s.get("daily_pnl", 0)
                pnl_pct = s.get("daily_pnl_pct", 0)
                st.metric("當日盈虧", f"${pnl:,.0f}",
                          delta=f"{'+' if pnl_pct>=0 else ''}{pnl_pct}%")
            with col4:
                st.metric("策略", report.get("strategy_id", "N/A"))

            tabs = st.tabs(["持倉", "NASDAQ 前十", "關注股", "原始 JSON"])
            with tabs[0]:
                if report.get("holdings"):
                    st.dataframe(pd.DataFrame(report["holdings"]), use_container_width=True)
                else:
                    st.info("當日無持倉")
            with tabs[1]:
                if report.get("nasdaq_top10"):
                    st.dataframe(pd.DataFrame(report["nasdaq_top10"]), use_container_width=True)
            with tabs[2]:
                for cat, stocks in report.get("watchlist", {}).items():
                    st.write(f"**{cat}**")
                    if stocks:
                        st.dataframe(pd.DataFrame(stocks), use_container_width=True)
            with tabs[3]:
                st.json(report)

# ──────────────────────────── 底部 ────────────────────────────

st.markdown("---")
st.markdown('<div class="disclaimer">⚠️ 本系統所有內容僅供資訊整理與研究參考，不構成任何投資建議。投資有風險，請自行評估。</div>', unsafe_allow_html=True)
