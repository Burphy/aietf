"""
Alpaca API Client 封裝
支援 Paper Trading 與 Live Trading 切換
"""
import logging
from typing import List, Optional

from alpaca.trading.client import TradingClient
from alpaca.trading.requests import (
    MarketOrderRequest,
    GetOrdersRequest,
    GetAssetsRequest,
)
from alpaca.trading.enums import OrderSide, TimeInForce, QueryOrderStatus, AssetClass
from alpaca.data.historical import StockHistoricalDataClient
from alpaca.data.requests import StockLatestQuoteRequest, StockBarsRequest
from alpaca.data.timeframe import TimeFrame

logger = logging.getLogger(__name__)


class AlpacaClient:
    """
    封裝 Alpaca API，提供統一介面存取交易與資料功能。
    Paper Trading 使用 paper=True，Live 使用 paper=False。
    """

    def __init__(self, api_key: str, secret_key: str, paper: bool = True):
        self.api_key = api_key
        self.secret_key = secret_key
        self.paper = paper
        self._trading: Optional[TradingClient] = None
        self._data: Optional[StockHistoricalDataClient] = None

    # ──────────────────────────── 連線 ────────────────────────────

    @property
    def trading(self) -> TradingClient:
        if self._trading is None:
            self._trading = TradingClient(
                api_key=self.api_key,
                secret_key=self.secret_key,
                paper=self.paper,
            )
        return self._trading

    @property
    def data(self) -> StockHistoricalDataClient:
        if self._data is None:
            self._data = StockHistoricalDataClient(
                api_key=self.api_key,
                secret_key=self.secret_key,
            )
        return self._data

    # ──────────────────────────── 帳戶 ────────────────────────────

    def get_account(self) -> dict:
        """取得帳戶資訊：現金、總市值、狀態"""
        acc = self.trading.get_account()
        return {
            "cash": float(acc.cash),
            "buying_power": float(acc.buying_power),
            "portfolio_value": float(acc.portfolio_value),
            "equity": float(acc.equity),
            "status": acc.status.value,
            "currency": acc.currency,
        }

    # ──────────────────────────── 持倉 ────────────────────────────

    def get_positions(self) -> List[dict]:
        """取得所有持倉清單"""
        positions = self.trading.get_all_positions()
        return [
            {
                "symbol": p.symbol,
                "qty": float(p.qty),
                "avg_entry_price": float(p.avg_entry_price),
                "current_price": float(p.current_price),
                "market_value": float(p.market_value),
                "unrealized_pl": float(p.unrealized_pl),
                "unrealized_plpc": float(p.unrealized_plpc),
                "change_today": float(p.change_today),
            }
            for p in positions
        ]

    # ──────────────────────────── 訂單 ────────────────────────────

    def place_market_order(
        self, symbol: str, qty: int, side: str
    ) -> dict:
        """
        下市價單。
        side: 'buy' 或 'sell'
        qty: 整數股數
        """
        if qty <= 0:
            logger.warning(f"[{symbol}] qty={qty}，跳過下單")
            return {}

        order_side = OrderSide.BUY if side == "buy" else OrderSide.SELL
        req = MarketOrderRequest(
            symbol=symbol,
            qty=qty,
            side=order_side,
            time_in_force=TimeInForce.DAY,
        )
        order = self.trading.submit_order(req)
        logger.info(f"[{symbol}] {side.upper()} {qty} 股，訂單 ID: {order.id}")
        return {
            "order_id": str(order.id),
            "symbol": order.symbol,
            "qty": int(order.qty),
            "side": order.side.value,
            "status": order.status.value,
        }

    def get_orders(self, status: str = "all") -> List[dict]:
        """取得訂單清單"""
        status_map = {
            "all": QueryOrderStatus.ALL,
            "open": QueryOrderStatus.OPEN,
            "closed": QueryOrderStatus.CLOSED,
        }
        req = GetOrdersRequest(status=status_map.get(status, QueryOrderStatus.ALL))
        orders = self.trading.get_orders(req)
        return [
            {
                "order_id": str(o.id),
                "symbol": o.symbol,
                "qty": float(o.qty) if o.qty else 0,
                "filled_qty": float(o.filled_qty) if o.filled_qty else 0,
                "side": o.side.value,
                "status": o.status.value,
                "filled_avg_price": float(o.filled_avg_price) if o.filled_avg_price else None,
                "submitted_at": str(o.submitted_at),
            }
            for o in orders
        ]

    def cancel_all_orders(self):
        """取消所有未成交訂單"""
        self.trading.cancel_orders()
        logger.info("已取消所有未成交訂單")

    # ──────────────────────────── 市場資料 ────────────────────────────

    def get_latest_quote(self, symbol: str) -> dict:
        """取得最新報價"""
        req = StockLatestQuoteRequest(symbol_or_symbols=symbol)
        quotes = self.data.get_stock_latest_quote(req)
        q = quotes[symbol]
        return {
            "symbol": symbol,
            "ask_price": float(q.ask_price),
            "bid_price": float(q.bid_price),
            "mid_price": (float(q.ask_price) + float(q.bid_price)) / 2,
        }

    def is_market_open(self) -> bool:
        """確認市場是否開盤"""
        clock = self.trading.get_clock()
        return clock.is_open
