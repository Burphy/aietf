"""
再平衡邏輯
根據策略分配比例，計算目標持倉與實際持倉差異，產生買賣訂單清單。
規則：只買整數股，每檔各佔 allocation_per_stock 比例的可投資資金。
"""
import math
import logging
from typing import List, Dict, Tuple

logger = logging.getLogger(__name__)


class Rebalancer:
    """
    計算再平衡所需的買賣訂單。
    不直接下單，只返回訂單清單供 TradingEngine 執行。
    """

    def calculate_orders(
        self,
        target_symbols: List[str],
        current_positions: List[dict],
        account_info: dict,
        allocation_per_stock: float = 0.10,
    ) -> Tuple[List[dict], List[dict]]:
        """
        計算再平衡訂單。

        Returns:
            (buy_orders, sell_orders)
            每筆訂單格式：{"symbol": str, "qty": int, "side": "buy"/"sell"}
        """
        investable_capital = float(account_info["portfolio_value"])
        target_value_per_stock = investable_capital * allocation_per_stock

        # 當前持倉 map
        current_map: Dict[str, dict] = {p["symbol"]: p for p in current_positions}
        target_set = set(target_symbols)
        current_set = set(current_map.keys())

        buy_orders = []
        sell_orders = []

        # ── 賣出不在目標清單的股票 ──
        for symbol in current_set - target_set:
            qty = int(current_map[symbol]["qty"])
            if qty > 0:
                sell_orders.append({"symbol": symbol, "qty": qty, "side": "sell"})
                logger.info(f"再平衡賣出：{symbol} {qty} 股（不在目標清單）")

        # ── 買入或補足目標清單股票 ──
        for symbol in target_set:
            # 需要即時股價，這裡用 placeholder，實際由 TradingEngine 填入
            current_qty = float(current_map[symbol]["qty"]) if symbol in current_map else 0
            current_price = float(current_map[symbol]["current_price"]) if symbol in current_map else None

            if current_price is None:
                # 無法取得股價，加入等待買入清單
                buy_orders.append({"symbol": symbol, "qty": -1, "side": "buy", "needs_price": True})
                continue

            target_qty = math.floor(target_value_per_stock / current_price)
            diff = target_qty - current_qty

            if diff > 0:
                buy_orders.append({"symbol": symbol, "qty": int(diff), "side": "buy"})
                logger.info(f"再平衡買入：{symbol} {diff} 股")
            elif diff < 0:
                sell_orders.append({"symbol": symbol, "qty": int(abs(diff)), "side": "sell"})
                logger.info(f"再平衡調減：{symbol} {abs(diff)} 股")

        return buy_orders, sell_orders

    def calculate_buy_qty(self, price: float, target_value: float) -> int:
        """計算可買整數股數（向下取整）"""
        if price <= 0:
            return 0
        return math.floor(target_value / price)

    def should_rebalance_monthly(self, today_date) -> bool:
        """判斷今天是否為月初（觸發每月再平衡）"""
        return today_date.day == 1

    def detect_new_funds(self, previous_cash: float, current_cash: float, threshold: float = 100.0) -> bool:
        """
        偵測是否有新資金進入帳戶。
        threshold: 現金增加超過此值才視為新資金
        """
        diff = current_cash - previous_cash
        if diff > threshold:
            logger.info(f"偵測到新資金：+${diff:.2f}")
            return True
        return False
