"""
多帳戶管理器
從 accounts/accounts.json 讀取帳戶結構，憑證統一透過 Settings 取得。
同時支援本機、GitHub Actions、Streamlit Cloud。
"""
import json
import logging
from pathlib import Path
from typing import Dict, List, Optional

from .client import AlpacaClient
from src.config.settings import Settings, find_repo_root

logger = logging.getLogger(__name__)


class AccountManager:
    """
    多帳戶管理器。
    accounts.json 定義帳戶結構，API 憑證透過 Settings 取得（支援 st.secrets / env）。
    """

    def __init__(self, accounts_path: Optional[str] = None):
        repo_root = find_repo_root()
        self.accounts_path = Path(accounts_path or repo_root / "accounts" / "accounts.json")
        self._accounts: Dict[str, dict] = {}
        self._load_accounts()

    def _load_accounts(self):
        """載入所有帳戶設定，憑證從 Settings 取得"""
        if not self.accounts_path.exists():
            raise FileNotFoundError(
                f"帳戶設定檔不存在：{self.accounts_path}\n"
                f"請確認 accounts/accounts.json 存在於 repo 根目錄。"
            )

        with open(self.accounts_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        for account in data.get("accounts", []):
            if not account.get("active", True):
                continue

            account_id = account["account_id"]

            # 從 Settings 取得憑證（支援 st.secrets 與 env var）
            creds = Settings.get_account_credentials(account_id)
            api_key = creds.get("api_key", "")
            secret_key = creds.get("secret_key", "")

            if not api_key or not secret_key:
                logger.warning(
                    f"帳戶 {account_id} 缺少 API 憑證，跳過載入。\n"
                    f"請在 Streamlit Secrets 或環境變數中設定："
                    f"ALPACA_API_KEY_{account_id.upper()} / ALPACA_SECRET_KEY_{account_id.upper()}"
                )
                continue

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
        return self.get_config(account_id).get("watchlist", {})

    def get_account_info(self, account_id: str) -> dict:
        """取得帳戶即時資訊"""
        return self.get_client(account_id).get_account()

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
