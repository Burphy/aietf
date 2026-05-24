"""
NASDAQ 市值前十分析
使用 QQQ ETF 成分股，依市值排序取前十名。
"""
import logging
from typing import List, Dict

import yfinance as yf
import pandas as pd

logger = logging.getLogger(__name__)

# QQQ 固定成分股（市值前十名，定期更新）
NASDAQ100_UNIVERSE = [
    "AAPL", "MSFT", "NVDA", "AMZN", "META",
    "GOOGL", "GOOG", "TSLA", "AVGO", "COST",
    "NFLX", "AMD", "ADBE", "QCOM", "INTC",
    "INTU", "TXN", "MU", "AMAT", "LRCX",
]


class NasdaqTop10:
    """取得 NASDAQ 市值前十名股票清單及其分析資料"""

    def get_top10(self) -> List[Dict]:
        """
        取得 NASDAQ 市值前十檔股票。
        Returns: 包含 symbol, market_cap, current_price, daily_change_pct 的清單
        """
        data = []
        for symbol in NASDAQ100_UNIVERSE[:20]:
            try:
                ticker = yf.Ticker(symbol)
                info = ticker.fast_info
                market_cap = getattr(info, "market_cap", None) or 0
                price = getattr(info, "last_price", None) or 0
                prev_close = getattr(info, "previous_close", None) or price
                change_pct = round((price - prev_close) / prev_close * 100, 2) if prev_close else 0

                data.append({
                    "symbol": symbol,
                    "market_cap": float(market_cap),
                    "current_price": float(price),
                    "daily_change_pct": float(change_pct),
                    "market_cap_b": round(float(market_cap) / 1e9, 1),
                })
            except Exception as e:
                logger.warning(f"[{symbol}] 市值取得失敗：{e}")

        # 依市值排序，取前十
        data.sort(key=lambda x: x["market_cap"], reverse=True)
        top10 = data[:10]

        # 加上排名
        for i, item in enumerate(top10, 1):
            item["rank"] = i

        logger.info(f"NASDAQ 前十：{[d['symbol'] for d in top10]}")
        return top10

    def get_top10_with_returns(self) -> List[Dict]:
        """取得前十名並附上 1D/1W/1M 報酬率"""
        from src.data.market_data import MarketData
        md = MarketData()
        top10 = self.get_top10()
        for item in top10:
            returns = md.get_returns(item["symbol"])
            item.update({
                "return_1d_pct": returns["1d"],
                "return_1w_pct": returns["1w"],
                "return_1m_pct": returns["1m"],
            })
        return top10
