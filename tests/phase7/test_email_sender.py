"""
Phase 7 測試：Email 通知系統
TC7-01 ~ TC7-05
"""
import pytest
from unittest.mock import patch, MagicMock


class TestEmailSender:

    def test_TC7_01_send_daily_report_called(self):
        """TC7-01: 日報發送方法可被正確呼叫"""
        from src.notifications.email_sender import EmailSender
        sender = EmailSender()
        with patch.object(sender, '_send', return_value=True) as mock_send:
            mock_report = {
                "report_date": "2025-05-24",
                "account_name": "Test",
                "strategy_id": "test",
                "summary": {"cash": 100000, "portfolio_value": 100000,
                            "daily_pnl": 0, "daily_pnl_pct": 0,
                            "buying_power": 200000, "currency": "USD"},
                "holdings": [],
                "nasdaq_top10": [],
                "watchlist": {},
                "trades_today": [],
                "benchmark": {"nasdaq_1d_pct": 0, "sp500_1d_pct": 0},
                "disclaimer": "test",
            }
            result = sender.send_daily_report(mock_report)
            assert mock_send.called

    def test_TC7_02_trade_notification_side_buy(self):
        """TC7-02: 買入交易通知包含正確資訊"""
        from src.notifications.email_sender import EmailSender
        sender = EmailSender()
        with patch.object(sender, '_send', return_value=True) as mock_send:
            sender.send_trade_notification("acc1", "AAPL", 10, "buy", 192.5)
            call_args = mock_send.call_args
            subject = call_args[0][1]
            assert "AAPL" in subject
            assert "買入" in subject

    def test_TC7_03_trade_notification_side_sell(self):
        """TC7-03: 賣出交易通知包含正確資訊"""
        from src.notifications.email_sender import EmailSender
        sender = EmailSender()
        with patch.object(sender, '_send', return_value=True) as mock_send:
            sender.send_trade_notification("acc1", "MSFT", 5, "sell")
            call_args = mock_send.call_args
            subject = call_args[0][1]
            assert "賣出" in subject

    def test_TC7_04_risk_alert_drawdown(self):
        """TC7-04: 回撤超標時發送警示"""
        from src.notifications.email_sender import EmailSender
        sender = EmailSender()
        with patch.object(sender, '_send', return_value=True) as mock_send:
            sender.send_risk_alert("acc1", 15.5)
            call_args = mock_send.call_args
            subject = call_args[0][1]
            assert "風險" in subject or "回撤" in subject

    def test_TC7_05_missing_config_skips_send(self):
        """TC7-05: 缺少 Email 設定時不拋出異常，返回 False"""
        from src.notifications.email_sender import EmailSender
        sender = EmailSender()
        sender.sender = ""
        sender.password = ""
        result = sender._send("test@test.com", "Subject", "<html>test</html>")
        assert result is False
