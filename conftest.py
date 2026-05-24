"""共用 pytest fixtures"""
import pytest
from unittest.mock import MagicMock


@pytest.fixture
def mock_account_info():
    return {
        "cash": 85000.0, "buying_power": 170000.0,
        "portfolio_value": 100000.0, "equity": 100000.0,
        "status": "ACTIVE", "currency": "USD",
    }


@pytest.fixture
def mock_positions():
    return [
        {"symbol": "AAPL", "qty": 10.0, "avg_entry_price": 180.0,
         "current_price": 192.0, "market_value": 1920.0,
         "unrealized_pl": 120.0, "unrealized_plpc": 0.0667, "change_today": 0.005},
        {"symbol": "MSFT", "qty": 8.0, "avg_entry_price": 370.0,
         "current_price": 390.0, "market_value": 3120.0,
         "unrealized_pl": 160.0, "unrealized_plpc": 0.054, "change_today": 0.003},
    ]


@pytest.fixture
def mock_alpaca_client(mock_account_info, mock_positions):
    client = MagicMock()
    client.get_account.return_value = mock_account_info
    client.get_positions.return_value = mock_positions
    client.is_market_open.return_value = True
    client.get_latest_quote.return_value = {"symbol": "AAPL", "ask_price": 192.5, "bid_price": 192.0, "mid_price": 192.25}
    client.place_market_order.return_value = {"order_id": "test-123", "symbol": "AAPL", "qty": 5, "side": "buy", "status": "accepted"}
    return client
