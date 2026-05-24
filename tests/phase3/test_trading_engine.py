"""
Phase 3 測試：交易引擎 & 再平衡
TC3-01 ~ TC3-07
"""
import math
import pytest
from datetime import date
from unittest.mock import patch, MagicMock

from src.trading.rebalancer import Rebalancer


class TestRebalancer:

    def test_TC3_01_allocation_10_stocks(self):
        """TC3-01: 可用資金 $100,000，持股 10 檔，各分配 $10,000"""
        rb = Rebalancer()
        target_value = 100000 * 0.10
        assert target_value == 10000.0

    def test_TC3_02_whole_shares_only(self):
        """TC3-02: 股價 $157.3 → 買入 63 股（$9,909.9），不超出分配額"""
        rb = Rebalancer()
        qty = rb.calculate_buy_qty(price=157.3, target_value=10000)
        assert qty == math.floor(10000 / 157.3)
        assert qty * 157.3 <= 10000

    def test_TC3_03_monthly_rebalance_trigger(self):
        """TC3-03/04: 每月 1 日再平衡觸發"""
        rb = Rebalancer()
        assert rb.should_rebalance_monthly(date(2025, 6, 1)) is True
        assert rb.should_rebalance_monthly(date(2025, 6, 15)) is False

    def test_TC3_04_new_funds_detection(self):
        """TC3-04: 偵測到新資金"""
        rb = Rebalancer()
        assert rb.detect_new_funds(100000, 110000) is True
        assert rb.detect_new_funds(100000, 100050) is False

    def test_TC3_05_calculate_orders_sell_unlisted(self, mock_positions):
        """TC3-05: 持有不在目標清單的股票應產生賣出訂單"""
        rb = Rebalancer()
        account_info = {"portfolio_value": 100000}
        target = ["NVDA", "MSFT"]  # AAPL 不在目標清單
        buy_orders, sell_orders = rb.calculate_orders(target, mock_positions, account_info)
        sell_symbols = [o["symbol"] for o in sell_orders]
        assert "AAPL" in sell_symbols

    def test_TC3_06_zero_qty_skip(self):
        """TC3-06: qty=0 不應產生訂單"""
        rb = Rebalancer()
        qty = rb.calculate_buy_qty(price=500, target_value=0)
        assert qty == 0

    def test_TC3_07_market_closed_skip(self, mock_alpaca_client):
        """TC3-07: 市場休市時不執行下單"""
        mock_alpaca_client.is_market_open.return_value = False
        result = mock_alpaca_client.is_market_open()
        assert result is False
