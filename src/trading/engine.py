"""
交易執行引擎
根據策略，對帳戶執行完整的分析→下單→再平衡流程。
支援多帳戶，每個帳戶同時只使用一個策略。
"""
import logging
import math
from datetime import date
from typing import List, Dict, Optional

from src.alpaca.client import AlpacaClient
from src.alpaca.account_manager import AccountManager
from src.trading.strategy_loader import StrategyLoader
from src.trading.rebalancer import Rebalancer
from src.data.nasdaq_top10 import NasdaqTop10
from src.data.market_data import MarketData
from src.notifications.email_sender import EmailSender

logger = logging.getLogger(__name__)


class TradingEngine:
    """
    核心交易執行引擎。
    run_account() 為單一帳戶執行完整交易流程。
    run_all_accounts() 遍歷所有帳戶。
    """

    def __init__(self):
        self.account_manager = AccountManager()
        self.strategy_loader = StrategyLoader()
        self.rebalancer = Rebalancer()
        self.market_data = MarketData()
        self.nasdaq_top10 = NasdaqTop10()
        self.email_sender = EmailSender()

    # ──────────────────────────── 主流程 ────────────────────────────

    def run_all_accounts(self, force_rebalance: bool = False) -> List[dict]:
        """遍歷所有帳戶，依序執行策略"""
        results = []
        for account_id in self.account_manager.get_all_account_ids():
            logger.info(f"═══ 處理帳戶：{account_id} ═══")
            try:
                result = self.run_account(account_id, force_rebalance=force_rebalance)
                results.append(result)
            except Exception as e:
                logger.error(f"帳戶 {account_id} 執行失敗：{e}")
                results.append({"account_id": account_id, "status": "error", "error": str(e)})
        return results

    def run_account(self, account_id: str, force_rebalance: bool = False) -> dict:
        """對單一帳戶執行完整策略流程"""
        client = self.account_manager.get_client(account_id)
        strategy = self.strategy_loader.get_strategy_for_account(account_id)

        # 1. 確認市場開盤
        if not client.is_market_open():
            logger.warning(f"[{account_id}] 市場未開盤，跳過交易")
            return {"account_id": account_id, "status": "market_closed"}

        # 2. 取得帳戶狀態
        account_info = client.get_account()
        positions = client.get_positions()
        logger.info(f"[{account_id}] 現金：${account_info['cash']:,.2f}，持倉：{len(positions)} 檔")

        # 3. 決定目標股票清單
        target_symbols = self._get_target_symbols(strategy)
        logger.info(f"[{account_id}] 目標持股：{target_symbols}")

        # 4. 判斷是否需要再平衡
        today = date.today()
        need_rebalance = (
            force_rebalance
            or self.rebalancer.should_rebalance_monthly(today)
            or self._check_position_drift(positions, target_symbols, account_info, strategy)
        )

        executed_trades = []
        if need_rebalance:
            logger.info(f"[{account_id}] 執行再平衡...")
            executed_trades = self._execute_rebalance(
                client, account_id, target_symbols, positions, account_info, strategy
            )
        else:
            logger.info(f"[{account_id}] 持倉正常，無需再平衡")

        return {
            "account_id": account_id,
            "status": "success",
            "strategy_id": strategy["strategy_id"],
            "target_symbols": target_symbols,
            "trades": executed_trades,
            "rebalanced": need_rebalance,
        }

    # ──────────────────────────── 目標股票 ────────────────────────────

    def _get_target_symbols(self, strategy: dict) -> List[str]:
        """根據策略 universe 決定目標股票清單"""
        universe = strategy["universe"]
        max_pos = strategy["max_positions"]

        if universe == "NASDAQ_TOP10_MARKET_CAP":
            top10 = self.nasdaq_top10.get_top10()
            return [s["symbol"] for s in top10[:max_pos]]

        elif universe == "CUSTOM_LIST":
            return strategy.get("custom_symbols", [])[:max_pos]

        elif universe == "SP500_TOP10":
            # 可擴充
            return []

        raise ValueError(f"未知的 universe：{universe}")

    # ──────────────────────────── 再平衡執行 ────────────────────────────

    def _execute_rebalance(
        self,
        client: AlpacaClient,
        account_id: str,
        target_symbols: List[str],
        positions: List[dict],
        account_info: dict,
        strategy: dict,
    ) -> List[dict]:
        """執行再平衡：先賣出不在清單的股票，再買入目標清單"""
        allocation = strategy["allocation_per_stock"]
        investable = float(account_info["portfolio_value"])
        target_value = investable * allocation

        executed = []
        current_map = {p["symbol"]: p for p in positions}
        target_set = set(target_symbols)

        # ── Step 1: 賣出不在目標清單的持倉 ──
        for symbol, pos in current_map.items():
            if symbol not in target_set:
                qty = int(float(pos["qty"]))
                if qty > 0:
                    result = client.place_market_order(symbol, qty, "sell")
                    if result:
                        executed.append(result)
                        self._notify_trade(account_id, symbol, qty, "sell", strategy)

        # ── Step 2: 買入目標清單（調整至目標數量）──
        for symbol in target_symbols:
            try:
                quote = client.get_latest_quote(symbol)
                price = quote["mid_price"]
            except Exception as e:
                logger.warning(f"[{symbol}] 無法取得報價：{e}，跳過")
                continue

            target_qty = math.floor(target_value / price)
            current_qty = int(float(current_map[symbol]["qty"])) if symbol in current_map else 0
            diff = target_qty - current_qty

            if diff > 0:
                result = client.place_market_order(symbol, diff, "buy")
                if result:
                    executed.append(result)
                    self._notify_trade(account_id, symbol, diff, "buy", strategy)
            elif diff < 0:
                result = client.place_market_order(symbol, abs(diff), "sell")
                if result:
                    executed.append(result)
                    self._notify_trade(account_id, symbol, abs(diff), "sell", strategy)

        logger.info(f"[{account_id}] 再平衡完成，執行 {len(executed)} 筆訂單")
        return executed

    # ──────────────────────────── 輔助方法 ────────────────────────────

    def _check_position_drift(
        self,
        positions: List[dict],
        target_symbols: List[str],
        account_info: dict,
        strategy: dict,
    ) -> bool:
        """判斷持倉是否偏離目標（有持股不在目標清單，或目標清單有漏買）"""
        current_symbols = {p["symbol"] for p in positions}
        target_set = set(target_symbols)
        # 有持股不在目標中，或目標清單有未持有的股票
        return bool(current_symbols - target_set) or bool(target_set - current_symbols)

    def _notify_trade(self, account_id: str, symbol: str, qty: int, side: str, strategy: dict):
        """交易即時通知"""
        if not strategy.get("notifications", {}).get("on_trade", True):
            return
        try:
            self.email_sender.send_trade_notification(account_id, symbol, qty, side)
        except Exception as e:
            logger.warning(f"交易通知發送失敗：{e}")
