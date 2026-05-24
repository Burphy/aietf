"""
本益比（PE Ratio）計算模組
本益比 = 股價 / 每股盈餘（EPS），反映市場對公司未來獲利的預期。
PE 越高表示市場給予越高的成長期望。
"""
import logging
from typing import Optional, List, Dict

import yfinance as yf

logger = logging.getLogger(__name__)


class PERatioCalculator:
    """個股本益比計算"""

    def get_pe_ratio(self, symbol: str) -> Optional[float]:
        """
        取得個股本益比（Trailing P/E）。
        Trailing P/E 使用過去 12 個月實際 EPS 計算。
        """
        try:
            ticker = yf.Ticker(symbol)
            pe = ticker.info.get("trailingPE")
            if pe:
                return round(float(pe), 2)
            # 嘗試 forward PE
            fpe = ticker.info.get("forwardPE")
            if fpe:
                return round(float(fpe), 2)
            return None
        except Exception as e:
            logger.warning(f"[{symbol}] PE Ratio 取得失敗：{e}")
            return None

    def get_pe_ratios_bulk(self, symbols: List[str]) -> Dict[str, Optional[float]]:
        """批次取得多檔股票的本益比"""
        result = {}
        for symbol in symbols:
            result[symbol] = self.get_pe_ratio(symbol)
        return result

    def evaluate_pe(self, pe: Optional[float]) -> str:
        """
        簡單評估本益比水準（白話說明）。
        僅供參考，不構成投資建議。
        """
        if pe is None:
            return "無法取得"
        if pe < 0:
            return "虧損中（負本益比）"
        if pe < 15:
            return "偏低（可能被低估或成長性低）"
        if pe < 25:
            return "合理區間"
        if pe < 40:
            return "偏高（市場給予較高成長期望）"
        return "非常高（需留意泡沫風險）"
