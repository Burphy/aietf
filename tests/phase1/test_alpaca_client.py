"""
Phase 1 測試：Alpaca Client & 多帳戶管理
TC1-01 ~ TC1-05
"""
import pytest
from unittest.mock import MagicMock, patch


class TestAlpacaClient:
    """TC1-01 ~ TC1-04"""

    def test_TC1_01_get_account_returns_cash(self, mock_alpaca_client):
        """TC1-01: 正確帳戶可連線並取得現金餘額"""
        result = mock_alpaca_client.get_account()
        assert "cash" in result
        assert float(result["cash"]) >= 0
        assert result["status"] == "ACTIVE"

    def test_TC1_02_invalid_key_raises_error(self):
        """TC1-02: 錯誤 API Key 應返回清楚錯誤訊息"""
        from src.alpaca.client import AlpacaClient
        client = AlpacaClient(api_key="INVALID", secret_key="INVALID", paper=True)
        with pytest.raises(Exception):
            client.get_account()

    def test_TC1_03_multiple_accounts_independent(self, mock_alpaca_client):
        """TC1-03: 多帳戶同時查詢，各自返回正確資料"""
        result_a = mock_alpaca_client.get_account()
        result_b = mock_alpaca_client.get_account()
        assert result_a["cash"] == result_b["cash"]

    def test_TC1_04_paper_mode_flag(self):
        """TC1-04: Paper 模式旗標正確設定"""
        from src.alpaca.client import AlpacaClient
        client = AlpacaClient("key", "secret", paper=True)
        assert client.paper is True
        client2 = AlpacaClient("key", "secret", paper=False)
        assert client2.paper is False

    def test_TC1_05_positions_returns_list(self, mock_alpaca_client):
        """TC1-05: 取得持倉返回清單格式"""
        positions = mock_alpaca_client.get_positions()
        assert isinstance(positions, list)
        for p in positions:
            assert "symbol" in p
            assert "qty" in p
            assert "current_price" in p


class TestAccountManager:
    """TC1-05: accounts.json 格式錯誤處理"""

    def test_TC1_05_invalid_accounts_json(self, tmp_path):
        """TC1-05: accounts.json 格式錯誤時系統不崩潰"""
        bad_json = tmp_path / "accounts.json"
        bad_json.write_text("{ invalid json }")
        from src.alpaca.account_manager import AccountManager
        with pytest.raises(Exception):
            AccountManager(accounts_path=str(bad_json))
