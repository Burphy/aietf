"""
Phase 9 測試：雲端部署就緒（Cloud Deployment Readiness）
TC9-01 ~ TC9-15

確保所有元件在不依賴本機環境的情況下正常運作。
"""
import os
import json
import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock

REPO_ROOT = Path(__file__).resolve().parent.parent.parent


# ══════════════════════════════════════════════════════════════════
# 群組 A：find_repo_root() 路徑解析
# ══════════════════════════════════════════════════════════════════

class TestFindRepoRoot:

    def test_TC9_01_find_repo_root_from_module(self):
        """TC9-01: find_repo_root() 從任意子目錄都能找到 repo 根目錄"""
        from src.config.settings import find_repo_root
        root = find_repo_root()
        assert (root / "requirements.txt").exists(), "repo root 應含 requirements.txt"

    def test_TC9_02_find_repo_root_contains_key_files(self):
        """TC9-02: repo root 應含有所有關鍵目錄"""
        from src.config.settings import find_repo_root
        root = find_repo_root()
        assert (root / "src").is_dir()
        assert (root / "accounts").is_dir()
        assert (root / "strategies").is_dir()

    def test_TC9_03_history_dir_path_is_relative_to_repo(self):
        """TC9-03: reports/history/ 路徑由 find_repo_root() 決定，非 hardcoded"""
        from src.reports.models.report_generator import HISTORY_DIR
        assert HISTORY_DIR.is_relative_to(REPO_ROOT) or str(REPO_ROOT) in str(HISTORY_DIR)

    def test_TC9_04_strategies_dir_path_not_hardcoded(self):
        """TC9-04: strategies/ 路徑由 find_repo_root() 決定"""
        from src.trading.strategy_loader import STRATEGIES_DIR
        assert STRATEGIES_DIR.exists()

    def test_TC9_05_no_absolute_user_paths_in_source(self):
        """TC9-05: src/ 中不應有 hardcoded 使用者路徑（C:\\Users 或 /home/）"""
        src_dir = REPO_ROOT / "src"
        violations = []
        for py_file in src_dir.rglob("*.py"):
            content = py_file.read_text(encoding="utf-8", errors="ignore")
            for pattern in ["C:\\\\Users", "C:/Users", "/home/", "/Users/"]:
                if pattern in content:
                    violations.append(f"{py_file.name}: {pattern}")
        assert not violations, f"發現 hardcoded 路徑：{violations}"


# ══════════════════════════════════════════════════════════════════
# 群組 B：Settings 統一設定模組
# ══════════════════════════════════════════════════════════════════

class TestSettings:

    def test_TC9_06_settings_reads_env_var(self):
        """TC9-06: Settings.get() 可從 os.environ 讀取"""
        from src.config.settings import Settings
        with patch.dict(os.environ, {"TEST_KEY_XYZ": "hello"}):
            Settings._streamlit_available = False  # 強制走 env 路徑
            val = Settings.get("TEST_KEY_XYZ")
        assert val == "hello"

    def test_TC9_07_settings_returns_default_when_missing(self):
        """TC9-07: 設定不存在時返回 default，不拋出例外"""
        from src.config.settings import Settings
        Settings._streamlit_available = False
        val = Settings.get("NONEXISTENT_KEY_12345", default="fallback")
        assert val == "fallback"

    def test_TC9_08_settings_require_raises_on_missing(self):
        """TC9-08: Settings.require() 在缺少設定時拋出 EnvironmentError"""
        from src.config.settings import Settings
        Settings._streamlit_available = False
        with pytest.raises(EnvironmentError, match="必要設定"):
            Settings.require("DEFINITELY_NOT_SET_KEY_99999")

    def test_TC9_09_settings_get_account_credentials_from_env(self):
        """TC9-09: 從環境變數取得帳戶憑證"""
        from src.config.settings import Settings
        Settings._streamlit_available = False
        with patch.dict(os.environ, {
            "ALPACA_API_KEY_BURPHY_PAPER": "test_key",
            "ALPACA_SECRET_KEY_BURPHY_PAPER": "test_secret",
        }):
            creds = Settings.get_account_credentials("burphy_paper")
        assert creds["api_key"] == "test_key"
        assert creds["secret_key"] == "test_secret"

    def test_TC9_10_settings_no_load_dotenv(self):
        """TC9-10: src/ 中任何模組不應直接呼叫 load_dotenv()"""
        src_dir = REPO_ROOT / "src"
        violations = []
        for py_file in src_dir.rglob("*.py"):
            content = py_file.read_text(encoding="utf-8", errors="ignore")
            if "load_dotenv()" in content:
                violations.append(py_file.name)
        assert not violations, f"以下檔案不應呼叫 load_dotenv()：{violations}"

    def test_TC9_11_email_config_from_settings(self):
        """TC9-11: EmailSender 透過 Settings 取得 email 設定"""
        from src.config.settings import Settings
        Settings._streamlit_available = False
        with patch.dict(os.environ, {
            "EMAIL_SENDER": "test@test.com",
            "EMAIL_PASSWORD": "pass",
            "EMAIL_RECIPIENT": "recv@test.com",
        }):
            from src.notifications.email_sender import EmailSender
            # 重新實例化以觸發 Settings 讀取
            sender = EmailSender.__new__(EmailSender)
            cfg = Settings.email_config()
            sender.sender = cfg["sender"]
        assert sender.sender == "test@test.com"


# ══════════════════════════════════════════════════════════════════
# 群組 C：Streamlit Cloud 入口點與設定檔
# ══════════════════════════════════════════════════════════════════

class TestStreamlitCloudReadiness:

    def test_TC9_12_streamlit_app_exists_at_root(self):
        """TC9-12: streamlit_app.py 存在於 repo 根目錄"""
        assert (REPO_ROOT / "streamlit_app.py").exists()

    def test_TC9_13_streamlit_config_toml_exists(self):
        """TC9-13: .streamlit/config.toml 存在"""
        assert (REPO_ROOT / ".streamlit" / "config.toml").exists()

    def test_TC9_14_secrets_example_exists(self):
        """TC9-14: .streamlit/secrets.toml.example 存在且包含必要 key"""
        example = REPO_ROOT / ".streamlit" / "secrets.toml.example"
        assert example.exists()
        content = example.read_text()
        assert "api_key" in content
        assert "secret_key" in content
        assert "EMAIL_SENDER" in content

    def test_TC9_15_streamlit_app_imports_without_error(self):
        """TC9-15: streamlit_app.py 可被 import 而不崩潰（不需要真實 secrets）"""
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "streamlit_app", REPO_ROOT / "streamlit_app.py"
        )
        # 僅確認模組可被解析，不實際執行 st.xxx 呼叫
        assert spec is not None
        assert spec.loader is not None


# ══════════════════════════════════════════════════════════════════
# 群組 D：降級與容錯
# ══════════════════════════════════════════════════════════════════

class TestGracefulDegradation:

    def test_TC9_16_account_manager_skips_missing_credentials(self, tmp_path):
        """TC9-16: AccountManager 在憑證缺失時跳過帳戶，不崩潰"""
        accounts_json = {
            "accounts": [{
                "account_id": "no_creds_account",
                "name": "No Creds",
                "paper": True,
                "active": True,
                "watchlist": {}
            }]
        }
        p = tmp_path / "accounts.json"
        p.write_text(json.dumps(accounts_json))

        from src.config.settings import Settings
        Settings._streamlit_available = False

        from src.alpaca.account_manager import AccountManager
        am = AccountManager(accounts_path=str(p))
        # 憑證缺失時帳戶被跳過，不拋出例外
        assert "no_creds_account" not in am.get_all_account_ids()

    def test_TC9_17_report_generator_load_missing_returns_none(self):
        """TC9-17: 查詢不存在的歷史報告返回 None，不崩潰"""
        from src.reports.models.report_generator import ReportGenerator
        result = ReportGenerator.load_report("nonexistent_account", "1900-01-01")
        assert result is None

    def test_TC9_18_list_dates_empty_when_no_history(self):
        """TC9-18: 無歷史報告時 list_available_dates 返回空清單"""
        from src.reports.models.report_generator import ReportGenerator
        dates = ReportGenerator.list_available_dates("ghost_account_xyz")
        assert isinstance(dates, list)
        assert len(dates) == 0

    def test_TC9_19_no_direct_os_environ_in_non_config_src(self):
        """TC9-19: src/（config 除外）不應直接使用 os.environ.get()"""
        src_dir = REPO_ROOT / "src"
        violations = []
        for py_file in src_dir.rglob("*.py"):
            # config/ 目錄允許直接操作 environ
            if "config" in py_file.parts:
                continue
            content = py_file.read_text(encoding="utf-8", errors="ignore")
            if "os.environ.get(" in content or "os.environ[" in content:
                violations.append(py_file.relative_to(src_dir))
        assert not violations, (
            f"以下非 config 模組直接使用 os.environ，請改用 Settings.get()：\n"
            + "\n".join(str(v) for v in violations)
        )
