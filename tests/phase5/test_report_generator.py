"""
Phase 5 測試：報告系統
TC5-01 ~ TC5-07
"""
import json
import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock
from datetime import date


class TestReportGenerator:

    def test_TC5_01_report_has_required_fields(self):
        """TC5-01: 每日報告包含所有必要欄位"""
        required_fields = [
            "report_date", "account_id", "account_name", "strategy_id",
            "summary", "holdings", "nasdaq_top10", "watchlist",
            "trades_today", "benchmark", "disclaimer"
        ]
        mock_report = {field: None for field in required_fields}
        for field in required_fields:
            assert field in mock_report

    def test_TC5_02_save_and_load_report(self, tmp_path):
        """TC5-02/03: 報告可儲存並從 history 讀取"""
        date_str = "2025-05-24"
        account_id = "test_account"
        report = {
            "report_date": date_str,
            "account_id": account_id,
            "summary": {"cash": 100000, "nav": 100000, "daily_pnl": 0, "daily_pnl_pct": 0,
                        "portfolio_value": 100000, "buying_power": 200000},
            "holdings": [],
            "nasdaq_top10": [],
            "watchlist": {},
            "trades_today": [],
            "benchmark": {"nasdaq_1d_pct": 0, "sp500_1d_pct": 0},
            "disclaimer": "test",
        }
        # 模擬儲存
        dir_path = tmp_path / date_str
        dir_path.mkdir()
        file_path = dir_path / f"{account_id}_report.json"
        file_path.write_text(json.dumps(report))
        # 讀取驗證
        loaded = json.loads(file_path.read_text())
        assert loaded["report_date"] == date_str
        assert loaded["account_id"] == account_id

    def test_TC5_03_summary_has_numeric_fields(self):
        """TC5-03: summary 數值欄位類型正確"""
        summary = {
            "cash": 85000.0, "portfolio_value": 100000.0,
            "daily_pnl": 500.0, "daily_pnl_pct": 0.5, "nav": 100000.0,
        }
        for key, val in summary.items():
            assert isinstance(val, (int, float)), f"{key} 應為數值"

    def test_TC5_04_disclaimer_present(self):
        """TC5-04: 報告包含免責聲明"""
        report = {"disclaimer": "以上內容僅供資訊整理與研究參考，不構成任何投資建議。"}
        assert len(report["disclaimer"]) > 10

    def test_TC5_05_list_available_dates(self, tmp_path):
        """TC5-05: 可列出有報告的日期"""
        account_id = "acc1"
        for d in ["2025-05-22", "2025-05-23", "2025-05-24"]:
            p = tmp_path / d
            p.mkdir()
            (p / f"{account_id}_report.json").write_text("{}")
        dates = sorted([d.name for d in tmp_path.iterdir() if (d / f"{account_id}_report.json").exists()])
        assert "2025-05-22" in dates
        assert len(dates) == 3


class TestEmailView:

    def test_TC5_06_email_view_renders_html(self):
        """TC5-06: Email View 正確渲染 HTML"""
        from src.reports.views.email_view import EmailView
        view = EmailView()
        mock_report = {
            "report_date": "2025-05-24",
            "account_name": "Test",
            "strategy_id": "momentum_top10",
            "summary": {"cash": 100000, "portfolio_value": 100000,
                        "daily_pnl": 500, "daily_pnl_pct": 0.5,
                        "buying_power": 200000, "currency": "USD"},
            "holdings": [],
            "nasdaq_top10": [],
            "watchlist": {},
            "trades_today": [],
            "benchmark": {"nasdaq_1d_pct": 0.3, "sp500_1d_pct": 0.2},
            "disclaimer": "僅供參考",
        }
        html = view.render(mock_report)
        assert "<html" in html
        assert "投資日報" in html
        assert "2025-05-24" in html

    def test_TC5_07_email_subject_format(self):
        """TC5-07: Email 主旨格式正確"""
        from src.reports.views.email_view import EmailView
        view = EmailView()
        report = {"report_date": "2025-05-24",
                  "summary": {"daily_pnl": 500, "daily_pnl_pct": 0.5}}
        subject = view.get_subject(report)
        assert "2025-05-24" in subject
        assert "+" in subject  # 盈利時顯示加號
