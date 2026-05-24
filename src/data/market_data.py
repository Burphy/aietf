"""
市場資料模組
提供個股即時股價、歷史報酬率、NAV 計算、回撤計算、基準比對。
使用 yfinance 作為資料來源。
"""
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Optional

import pandas as pd
import numpy as np
import yfinance as yf

logger = logging.getLogger(__name__)


class MarketData:
    """個股與基準指數資料取得"""

    BENCHMARK_MAP = {
        "NASDAQ": "^IXIC",
        "SP500": "^GSPC",
        "QQQ": "QQQ",
    }

    # ──────────────────────────── 即時報價 ────────────────────────────

    def get_current_price(self, symbol: str) -> Optional[float]:
        """取得個股最新收盤價"""
        try:
            ticker = yf.Ticker(symbol)
            info = ticker.fast_info
            return float(info.last_price)
        except Exception as e:
            logger.warning(f"[{symbol}] 無法取得股價：{e}")
            return None

    def get_current_prices(self, symbols: List[str]) -> Dict[str, float]:
        """批次取得多檔股票最新股價"""
        result = {}
        try:
            data = yf.download(symbols, period="1d", auto_adjust=True, progress=False)
            if "Close" in data.columns:
                for symbol in symbols:
                    try:
                        price = float(data["Close"][symbol].dropna().iloc[-1])
                        result[symbol] = price
                    except Exception:
                        result[symbol] = self.get_current_price(symbol) or 0.0
        except Exception as e:
            logger.warning(f"批次取得股價失敗：{e}")
            for symbol in symbols:
                result[symbol] = self.get_current_price(symbol) or 0.0
        return result

    # ──────────────────────────── 報酬率 ────────────────────────────

    def get_returns(self, symbol: str) -> Dict[str, float]:
        """計算個股 1日、1週、1月報酬率"""
        try:
            ticker = yf.Ticker(symbol)
            hist = ticker.history(period="35d")
            if hist.empty:
                return {"1d": 0.0, "1w": 0.0, "1m": 0.0}

            close = hist["Close"]
            latest = float(close.iloc[-1])

            def pct(days):
                if len(close) > days:
                    past = float(close.iloc[-days - 1])
                    return round((latest - past) / past * 100, 2) if past else 0.0
                return 0.0

            return {
                "1d": pct(1),
                "1w": pct(5),
                "1m": pct(22),
            }
        except Exception as e:
            logger.warning(f"[{symbol}] 報酬率計算失敗：{e}")
            return {"1d": 0.0, "1w": 0.0, "1m": 0.0}

    # ──────────────────────────── NAV & 回撤 ────────────────────────────

    def calculate_nav_series(self, daily_reports: List[dict]) -> pd.Series:
        """從歷史報告計算 NAV 時間序列"""
        data = {}
        for r in daily_reports:
            date_str = r.get("report_date")
            nav = r.get("summary", {}).get("nav", 0)
            if date_str and nav:
                data[pd.to_datetime(date_str)] = nav
        if not data:
            return pd.Series(dtype=float)
        series = pd.Series(data).sort_index()
        return series

    def calculate_drawdown(self, nav_series: pd.Series) -> pd.Series:
        """
        計算回撤序列（從歷史高點回落的百分比）。
        回撤（Drawdown）= 從歷史最高點下降的幅度，用來衡量風險。
        """
        if nav_series.empty:
            return pd.Series(dtype=float)
        rolling_max = nav_series.cummax()
        drawdown = (nav_series - rolling_max) / rolling_max * 100
        return drawdown

    # ──────────────────────────── 基準指數 ────────────────────────────

    def get_benchmark_returns(self, period: str = "1y") -> Dict[str, pd.Series]:
        """取得 NASDAQ 與 S&P500 歷史報酬序列"""
        result = {}
        for name, ticker in self.BENCHMARK_MAP.items():
            try:
                hist = yf.download(ticker, period=period, auto_adjust=True, progress=False)
                if not hist.empty:
                    close = hist["Close"].squeeze()
                    normalized = (close / close.iloc[0]) * 100
                    result[name] = normalized
            except Exception as e:
                logger.warning(f"基準 {name} 取得失敗：{e}")
        return result

    def get_benchmark_daily_returns(self) -> Dict[str, float]:
        """取得 NASDAQ 與 S&P500 今日漲跌幅"""
        result = {}
        for name, ticker in {"NASDAQ": "^IXIC", "SP500": "^GSPC"}.items():
            try:
                hist = yf.download(ticker, period="2d", auto_adjust=True, progress=False)
                close = hist["Close"].squeeze()
                if len(close) >= 2:
                    ret = round(float((close.iloc[-1] - close.iloc[-2]) / close.iloc[-2] * 100), 2)
                    result[name] = ret
            except Exception as e:
                logger.warning(f"[{name}] 日報酬取得失敗：{e}")
                result[name] = 0.0
        return result
