"""
Phase 8 測試：GitHub Actions 整合
TC8-01 ~ TC8-05
"""
import pytest
import yaml
from pathlib import Path

BASE_DIR = Path(__file__).parent.parent.parent


class TestGitHubActions:

    def test_TC8_01_daily_trading_yml_exists(self):
        """TC8-01: daily_trading.yml 存在"""
        assert (BASE_DIR / ".github" / "workflows" / "daily_trading.yml").exists()

    def test_TC8_02_daily_report_yml_exists(self):
        """TC8-02: daily_report.yml 存在"""
        assert (BASE_DIR / ".github" / "workflows" / "daily_report.yml").exists()

    def test_TC8_03_trading_workflow_has_schedule(self):
        """TC8-03: 交易 Workflow 有 cron 排程"""
        path = BASE_DIR / ".github" / "workflows" / "daily_trading.yml"
        with open(path) as f:
            wf = yaml.safe_load(f)
        assert "schedule" in wf["on"]
        crons = [s["cron"] for s in wf["on"]["schedule"]]
        assert any("14" in c for c in crons)  # UTC 14:35

    def test_TC8_04_report_workflow_has_schedule(self):
        """TC8-04: 報告 Workflow 有 cron 排程（UTC 22:00）"""
        path = BASE_DIR / ".github" / "workflows" / "daily_report.yml"
        with open(path) as f:
            wf = yaml.safe_load(f)
        crons = [s["cron"] for s in wf["on"]["schedule"]]
        assert any("22" in c for c in crons)

    def test_TC8_05_secrets_used_not_hardcoded(self):
        """TC8-05: Workflow 使用 secrets，不含 hardcoded API key"""
        for yml_name in ["daily_trading.yml", "daily_report.yml"]:
            path = BASE_DIR / ".github" / "workflows" / yml_name
            content = path.read_text()
            assert "PKN7G4EMIFON2CZEOORL2MBEPJ" not in content
            assert "AM7hhFTAST3iRHNuuNtRTErG3kZCieM254V8WcdpiQFG" not in content
            assert "secrets." in content
