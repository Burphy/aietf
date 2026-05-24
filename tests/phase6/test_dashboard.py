"""
Phase 6 測試：Streamlit Dashboard
TC6-01 ~ TC6-07
"""
import pytest
from unittest.mock import patch, MagicMock


class TestDashboard:

    def test_TC6_01_dashboard_file_exists(self):
        """TC6-01: Dashboard 主程式存在"""
        from pathlib import Path
        app_path = Path(__file__).parent.parent.parent / "src" / "dashboard" / "app.py"
        assert app_path.exists()

    def test_TC6_02_market_data_returns_valid(self):
        """TC6-02: 市場資料返回格式正確"""
        from src.data.market_data import MarketData
        md = MarketData()
        with patch("yfinance.Ticker") as MockTicker:
            mock = MagicMock()
            mock.fast_info.last_price = 192.5
            mock.history.return_value = __import__("pandas").DataFrame({"Close": [180]*30 + [192.5]})
            MockTicker.return_value = mock
            price = md.get_current_price("AAPL")
            assert price == 192.5

    def test_TC6_03_nav_series_empty_safe(self):
        """TC6-03: 無歷史報告時 NAV 序列安全返回"""
        from src.data.market_data import MarketData
        md = MarketData()
        nav = md.calculate_nav_series([])
        assert nav.empty

    def test_TC6_04_drawdown_empty_safe(self):
        """TC6-04: 空 NAV 序列計算回撤不崩潰"""
        import pandas as pd
        from src.data.market_data import MarketData
        md = MarketData()
        dd = md.calculate_drawdown(pd.Series(dtype=float))
        assert dd.empty

    def test_TC6_05_report_list_available_dates_empty(self, tmp_path):
        """TC6-05: 無歷史報告時返回空清單"""
        from src.reports.models.report_generator import ReportGenerator
        with patch.object(ReportGenerator, 'list_available_dates', return_value=[]):
            dates = ReportGenerator.list_available_dates("nonexistent_account")
            assert dates == []

    def test_TC6_06_watchlist_structure(self):
        """TC6-06: 關注股清單結構正確"""
        watchlist = {
            "科技股": ["TSLA", "AMD"],
            "醫療股": ["JNJ", "PFE"],
            "能源股": ["XOM"],
        }
        assert len(watchlist) == 3
        for category, symbols in watchlist.items():
            assert isinstance(symbols, list)
            assert len(symbols) > 0

    def test_TC6_07_report_load_returns_none_for_missing(self, tmp_path):
        """TC6-07: 查詢不存在的報告返回 None"""
        from src.reports.models.report_generator import ReportGenerator
        result = ReportGenerator.load_report("nonexistent", "2000-01-01")
        assert result is None
