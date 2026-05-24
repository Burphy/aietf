"""
報告生成器（Model 層）
生成標準化 JSON 格式的每日報告，並儲存至 reports/history/。
View 層（Email/HTML）負責呈現，與 Model 完全分離。
"""
import json
import logging
from datetime import date, datetime
from pathlib import Path
from typing import List, Optional

from src.alpaca.account_manager import AccountManager
from src.data.market_data import MarketData
from src.data.nasdaq_top10 import NasdaqTop10
from src.data.pe_ratio import PERatioCalculator
from src.trading.strategy_loader import StrategyLoader

logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent.parent.parent.parent
HISTORY_DIR = BASE_DIR / "reports" / "history"


class ReportGenerator:
    """
    每日報告生成器（Model 層）。
    輸出純 JSON，不包含任何呈現邏輯。
    """

    def __init__(self):
        self.account_manager = AccountManager()
        self.market_data = MarketData()
        self.nasdaq_top10 = NasdaqTop10()
        self.pe_calculator = PERatioCalculator()
        self.strategy_loader = StrategyLoader()

    def generate_report(self, account_id: str, report_date: Optional[date] = None) -> dict:
        """生成單一帳戶的每日報告 JSON"""
        today = report_date or date.today()
        today_str = today.strftime("%Y-%m-%d")

        logger.info(f"生成報告：{account_id} / {today_str}")

        client = self.account_manager.get_client(account_id)
        config = self.account_manager.get_config(account_id)
        watchlist = self.account_manager.get_watchlist(account_id)

        # ── 帳戶基本資訊 ──
        account_info = client.get_account()
        positions = client.get_positions()
        orders_today = client.get_orders(status="closed")

        # ── 持倉詳細資料 ──
        holdings = self._build_holdings(positions)

        # ── 帳戶摘要 ──
        nav = float(account_info["portfolio_value"])
        previous_nav = self._get_previous_nav(account_id, today_str)
        daily_pnl = nav - previous_nav if previous_nav else 0
        daily_pnl_pct = round(daily_pnl / previous_nav * 100, 2) if previous_nav else 0

        # ── NASDAQ 前十 ──
        nasdaq_top10 = self.nasdaq_top10.get_top10_with_returns()

        # ── 關注股 ──
        watchlist_data = self._build_watchlist(watchlist)

        # ── 基準指數今日表現 ──
        benchmarks = self.market_data.get_benchmark_daily_returns()

        # ── 策略資訊 ──
        try:
            strategy = self.strategy_loader.get_strategy_for_account(account_id)
            strategy_id = strategy["strategy_id"]
        except Exception:
            strategy_id = "unknown"

        report = {
            "report_date": today_str,
            "generated_at": datetime.now().isoformat(),
            "account_id": account_id,
            "account_name": config.get("name", account_id),
            "strategy_id": strategy_id,
            "summary": {
                "cash": float(account_info["cash"]),
                "portfolio_value": nav,
                "buying_power": float(account_info["buying_power"]),
                "daily_pnl": round(daily_pnl, 2),
                "daily_pnl_pct": daily_pnl_pct,
                "nav": nav,
                "currency": account_info.get("currency", "USD"),
            },
            "holdings": holdings,
            "nasdaq_top10": nasdaq_top10,
            "watchlist": watchlist_data,
            "trades_today": orders_today[:20],
            "benchmark": {
                "nasdaq_1d_pct": benchmarks.get("NASDAQ", 0),
                "sp500_1d_pct": benchmarks.get("SP500", 0),
            },
            "disclaimer": "以上內容僅供資訊整理與研究參考，不構成任何投資建議。投資有風險，請自行評估。",
        }

        self._save_report(account_id, today_str, report)
        return report

    def generate_all_accounts(self, report_date: Optional[date] = None) -> List[dict]:
        """為所有帳戶生成報告"""
        reports = []
        for account_id in self.account_manager.get_all_account_ids():
            try:
                report = self.generate_report(account_id, report_date)
                reports.append(report)
            except Exception as e:
                logger.error(f"帳戶 {account_id} 報告生成失敗：{e}")
        return reports

    # ──────────────────────────── 私有方法 ────────────────────────────

    def _build_holdings(self, positions: List[dict]) -> List[dict]:
        """構建持倉詳細資料（含報酬率與本益比）"""
        if not positions:
            return []

        symbols = [p["symbol"] for p in positions]
        pe_ratios = self.pe_calculator.get_pe_ratios_bulk(symbols)

        holdings = []
        for p in positions:
            symbol = p["symbol"]
            returns = self.market_data.get_returns(symbol)
            pe = pe_ratios.get(symbol)

            holdings.append({
                "symbol": symbol,
                "qty": float(p["qty"]),
                "avg_entry_price": float(p["avg_entry_price"]),
                "current_price": float(p["current_price"]),
                "market_value": float(p["market_value"]),
                "unrealized_pnl": float(p["unrealized_pl"]),
                "unrealized_pnl_pct": round(float(p["unrealized_plpc"]) * 100, 2),
                "return_1d_pct": returns["1d"],
                "return_1w_pct": returns["1w"],
                "return_1m_pct": returns["1m"],
                "pe_ratio": pe,
                "pe_evaluation": self.pe_calculator.evaluate_pe(pe),
            })
        return holdings

    def _build_watchlist(self, watchlist: dict) -> dict:
        """構建關注股資料（三大類別）"""
        result = {}
        for category, symbols in watchlist.items():
            items = []
            for symbol in symbols:
                try:
                    price = self.market_data.get_current_price(symbol)
                    returns = self.market_data.get_returns(symbol)
                    items.append({
                        "symbol": symbol,
                        "current_price": price,
                        "return_1d_pct": returns["1d"],
                    })
                except Exception:
                    items.append({"symbol": symbol, "current_price": None, "return_1d_pct": 0})
            result[category] = items
        return result

    def _get_previous_nav(self, account_id: str, today_str: str) -> Optional[float]:
        """從歷史報告取得前一天的 NAV"""
        history_dir = HISTORY_DIR
        if not history_dir.exists():
            return None
        report_files = sorted(history_dir.glob(f"*/{account_id}_report.json"))
        for f in reversed(report_files):
            if f.parent.name < today_str:
                try:
                    with open(f, "r", encoding="utf-8") as fp:
                        data = json.load(fp)
                    return data.get("summary", {}).get("nav")
                except Exception:
                    pass
        return None

    def _save_report(self, account_id: str, date_str: str, report: dict):
        """儲存報告至 reports/history/YYYY-MM-DD/"""
        dir_path = HISTORY_DIR / date_str
        dir_path.mkdir(parents=True, exist_ok=True)
        file_path = dir_path / f"{account_id}_report.json"
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        logger.info(f"報告已儲存：{file_path}")

    @staticmethod
    def load_report(account_id: str, date_str: str) -> Optional[dict]:
        """載入指定日期的歷史報告"""
        path = HISTORY_DIR / date_str / f"{account_id}_report.json"
        if not path.exists():
            return None
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)

    @staticmethod
    def list_available_dates(account_id: str) -> List[str]:
        """列出有歷史報告的日期清單"""
        if not HISTORY_DIR.exists():
            return []
        dates = []
        for d in sorted(HISTORY_DIR.iterdir(), reverse=True):
            if (d / f"{account_id}_report.json").exists():
                dates.append(d.name)
        return dates
