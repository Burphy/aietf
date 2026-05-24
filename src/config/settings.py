"""
統一設定模組 — 同時支援本機、GitHub Actions、Streamlit Cloud

讀取優先順序：
  1. st.secrets（Streamlit Community Cloud）
  2. os.environ（GitHub Actions / 本機 .env）
  3. 預設值

路徑解析：
  find_repo_root() 從任意檔案位置向上找到含 requirements.txt 的 repo 根目錄，
  確保在 Streamlit Cloud（/mount/src/...）與本機環境下路徑一致。
"""
import os
import logging
from pathlib import Path
from typing import Any, Optional

logger = logging.getLogger(__name__)

# ──────────────────────────── 路徑工具 ────────────────────────────

def find_repo_root() -> Path:
    """
    從目前工作目錄或 __file__ 向上尋找 repo 根目錄。
    判斷依據：目錄中存在 requirements.txt。
    支援 Streamlit Cloud（/mount/src/<repo>/）與本機環境。
    """
    # 先嘗試從當前工作目錄找
    candidates = [Path.cwd()]

    # 再嘗試從本模組位置向上找
    here = Path(__file__).resolve()
    for parent in [here] + list(here.parents):
        candidates.append(parent)

    seen = set()
    for candidate in candidates:
        for path in [candidate] + list(candidate.parents):
            if path in seen:
                continue
            seen.add(path)
            if (path / "requirements.txt").exists():
                logger.debug(f"找到 repo 根目錄：{path}")
                return path

    # 最後保底：回傳當前工作目錄
    logger.warning("找不到 repo 根目錄，使用當前工作目錄")
    return Path.cwd()


REPO_ROOT = find_repo_root()


# ──────────────────────────── Settings 類別 ────────────────────────────

class Settings:
    """
    統一設定存取介面。

    在 Streamlit Cloud：從 st.secrets 讀取（TOML 格式）
    在 GitHub Actions / 本機：從 os.environ 讀取

    使用方式：
        Settings.get("ALPACA_API_KEY_BURPHY")
        Settings.get("EMAIL_SENDER", default="")
    """

    _streamlit_available: Optional[bool] = None

    @classmethod
    def _check_streamlit(cls) -> bool:
        """偵測是否在 Streamlit 環境中執行"""
        if cls._streamlit_available is not None:
            return cls._streamlit_available
        try:
            import streamlit as st
            # 嘗試存取 secrets（在非 Streamlit 環境會拋出例外）
            _ = st.secrets
            cls._streamlit_available = True
        except Exception:
            cls._streamlit_available = False
        return cls._streamlit_available

    @classmethod
    def get(cls, key: str, default: Any = None) -> Any:
        """取得設定值，優先從 st.secrets，降級至 os.environ"""
        # 1. 嘗試 Streamlit secrets（支援巢狀 key，如 "alpaca.api_key"）
        if cls._check_streamlit():
            try:
                import streamlit as st
                # 支援點記號存取巢狀結構：e.g. "alpaca.burphy.api_key"
                parts = key.split(".")
                val = st.secrets
                for part in parts:
                    val = val[part]
                if val is not None:
                    return val
            except (KeyError, Exception):
                pass

        # 2. 降級至環境變數
        env_val = os.environ.get(key)
        if env_val is not None:
            return env_val

        return default

    @classmethod
    def require(cls, key: str) -> str:
        """取得必要設定值，若不存在則拋出例外"""
        val = cls.get(key)
        if not val:
            raise EnvironmentError(
                f"必要設定 '{key}' 未設定。\n"
                f"本機：請在 .env 或環境變數中設定。\n"
                f"Streamlit Cloud：請在 App Settings > Secrets 中設定。"
            )
        return str(val)

    @classmethod
    def get_account_credentials(cls, account_id: str) -> dict:
        """
        取得帳戶 API 憑證。
        支援 Streamlit secrets 巢狀結構：
            [accounts.burphy_paper]
            api_key = "..."
            secret_key = "..."
        """
        # 嘗試從 st.secrets 的巢狀結構取得
        if cls._check_streamlit():
            try:
                import streamlit as st
                acc_secrets = st.secrets.get("accounts", {}).get(account_id, {})
                if acc_secrets.get("api_key"):
                    return {
                        "api_key": acc_secrets["api_key"],
                        "secret_key": acc_secrets["secret_key"],
                    }
            except Exception:
                pass

        # 降級：從環境變數取得（格式：ALPACA_API_KEY_{ACCOUNT_ID.upper()}）
        env_prefix = account_id.upper().replace("-", "_")
        return {
            "api_key": os.environ.get(f"ALPACA_API_KEY_{env_prefix}", ""),
            "secret_key": os.environ.get(f"ALPACA_SECRET_KEY_{env_prefix}", ""),
        }

    # ── 常用設定捷徑 ──

    @classmethod
    def email_config(cls) -> dict:
        return {
            "sender":    cls.get("EMAIL_SENDER", ""),
            "password":  cls.get("EMAIL_PASSWORD", ""),
            "recipient": cls.get("EMAIL_RECIPIENT", ""),
            "smtp_host": cls.get("SMTP_HOST", "smtp.gmail.com"),
            "smtp_port": int(cls.get("SMTP_PORT", 587)),
        }

    @classmethod
    def is_configured(cls) -> bool:
        """確認至少有一個帳戶的 API 憑證已設定"""
        from src.alpaca.account_manager import AccountManager
        try:
            am = AccountManager()
            return len(am.get_all_account_ids()) > 0
        except Exception:
            return False
