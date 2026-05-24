"""
多帳戶管理器
從 accounts/accounts.json 讀取所有帳戶設定，統一管理 AlpacaClient 實例。
"""
import json
import os
import logging
from pathlib import Path
from typing import Dict, List, Optional

from .client import AlpacaClient

logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent.parent.parent


class AccountManager:
    """
    多帳戶管理器。
    支援動態讀取帳戶設定，API Key 可從環境變數或 JSON 直接設定。
    """

    def __init__(self, accounts_path: Optional[str] = None):
        self.accounts_path = Path(accounts_path or BASE_DIR / "accounts" / "accounts.json")
        self._accounts: Dict[str, dict] = {}
        self._load_accounts()

    def _resolve_value(self, value: str) -> str:
        """若值以 ${...} 格式，從環境變數取得"""
        if isinstance(value, str) and value.startswith("${") and value.endswith("}"):
            env_key = value[2:-1]
            resolved = os.environ.get(env_key, "")
            if not resolved:
                logger.warning(f"環境變數 {env_key} 未設定")
            return resolved
        return value

    def _load_accounts(self):
        """載入所有帳戶設定"""
        if not self.accounts_path.exists():
            raise FileNotFoundError(f"帳戶設定檔不存在：{self.accounts_path}")

        with open(self.accounts_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        for account in data.get("accounts", []):
            if not account.get("active", True):
                continue

            account_id = account["account_id"]
            api_key = self._resolve_value(account["api_key"])
            secret_key = self._resolve_value(account["secret_key"])
            paper = account.get("paper", True)

            self._accounts[account_id] = {
                "config": account,
                "client": AlpacaClient(
                    api_key=api_key,
                    secret_key=secret_key,
                    paper=paper,
                ),
            }
            logger.info(f"帳戶載入成功：{account_id} ({'Paper' if paper else 'Live'})")

    # ──────────────────────────── 存取方法 ────────────────────────────

    def get_all_account_ids(self) -> List[str]:
        return list(self._accounts.keys())

    def get_client(self, account_id: str) -> AlpacaClient:
        if account_id not in self._accounts:
            raise ValueError(f"帳戶不存在：{account_id}")
        return self._accounts[account_id]["client"]

    def get_config(self, account_id: str) -> dict:
        if account_id not in self._accounts:
            raise ValueError(f"帳戶不存在：{account_id}")
        return self._accounts[account_id]["config"]

    def get_watchlist(self, account_id: str) -> dict:
        """取得帳戶的關注股清單（三大類別）"""
        config = self.get_config(account_id)
        return config.get("watchlist", {})

    def get_account_info(self, account_id: str) -> dict:
        """取得帳戶即時資訊"""
        client = self.get_client(account_id)
        return client.get_account()

    def get_all_accounts_summary(self) -> List[dict]:
        """取得所有帳戶的摘要資訊"""
        summaries = []
        for account_id in self.get_all_account_ids():
            try:
                info = self.get_account_info(account_id)
                config = self.get_config(account_id)
                summaries.append({
                    "account_id": account_id,
                    "name": config.get("name", account_id),
                    **info,
                })
            except Exception as e:
                logger.error(f"帳戶 {account_id} 資訊取得失敗：{e}")
        return summaries
