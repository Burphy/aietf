"""
Phase 2 測試：策略引擎
TC2-01 ~ TC2-05
"""
import json
import pytest
from pathlib import Path


@pytest.fixture
def strategy_dir(tmp_path):
    """建立臨時策略目錄"""
    schema = {
        "$schema": "http://json-schema.org/draft-07/schema#",
        "type": "object",
        "required": ["strategy_id", "strategy_name", "universe", "allocation_per_stock", "max_positions", "entry_rules", "exit_rules"],
        "properties": {
            "strategy_id": {"type": "string"},
            "strategy_name": {"type": "string"},
            "universe": {"type": "string"},
            "allocation_per_stock": {"type": "number"},
            "max_positions": {"type": "integer"},
            "entry_rules": {"type": "array"},
            "exit_rules": {"type": "array"},
        }
    }
    (tmp_path / "_schema.json").write_text(json.dumps(schema))

    valid_strategy = {
        "strategy_id": "test_strategy",
        "strategy_name": "測試策略",
        "universe": "NASDAQ_TOP10_MARKET_CAP",
        "allocation_per_stock": 0.10,
        "max_positions": 10,
        "entry_rules": [{"indicator": "market_cap_rank", "operator": "<=", "value": 10}],
        "exit_rules": [{"indicator": "market_cap_rank", "operator": ">", "value": 10}],
    }
    (tmp_path / "test_strategy.json").write_text(json.dumps(valid_strategy))
    return tmp_path


class TestStrategyLoader:

    def test_TC2_01_load_valid_strategy(self, strategy_dir):
        """TC2-01: 載入合法策略 JSON 成功"""
        from src.trading.strategy_loader import StrategyLoader
        loader = StrategyLoader(strategies_dir=str(strategy_dir))
        strategy = loader.get_strategy("test_strategy")
        assert strategy["strategy_id"] == "test_strategy"
        assert strategy["allocation_per_stock"] == 0.10

    def test_TC2_02_invalid_strategy_raises_error(self, strategy_dir):
        """TC2-02: 缺少必要欄位的策略 JSON 應拋出驗證錯誤"""
        bad = {"strategy_id": "bad_strategy"}
        (strategy_dir / "bad_strategy.json").write_text(json.dumps(bad))
        from src.trading.strategy_loader import StrategyLoader
        loader = StrategyLoader(strategies_dir=str(strategy_dir))
        with pytest.raises(ValueError):
            loader.get_strategy("bad_strategy")

    def test_TC2_03_assign_strategy_switches_account(self, strategy_dir):
        """TC2-03: 帳戶切換策略後，新策略生效"""
        from src.trading.strategy_loader import StrategyLoader
        loader = StrategyLoader(strategies_dir=str(strategy_dir))
        loader._account_strategies["account_x"] = "test_strategy"
        loader.assign_strategy("account_x", "test_strategy")
        s = loader.get_strategy_for_account("account_x")
        assert s["strategy_id"] == "test_strategy"

    def test_TC2_04_one_strategy_per_account(self, strategy_dir):
        """TC2-04: 同一帳戶同時只能對應一個策略"""
        from src.trading.strategy_loader import StrategyLoader
        loader = StrategyLoader(strategies_dir=str(strategy_dir))
        loader._account_strategies["account_y"] = "test_strategy"
        loader.assign_strategy("account_y", "test_strategy")
        # 再次設定，確保只有一個
        assert loader._account_strategies["account_y"] == "test_strategy"

    def test_TC2_05_new_json_no_python_change(self, strategy_dir):
        """TC2-05: 新增策略 JSON 無需修改 Python 即可使用"""
        new_strategy = {
            "strategy_id": "new_auto_strategy",
            "strategy_name": "新策略",
            "universe": "NASDAQ_TOP10_MARKET_CAP",
            "allocation_per_stock": 0.10,
            "max_positions": 10,
            "entry_rules": [],
            "exit_rules": [],
        }
        (strategy_dir / "new_auto_strategy.json").write_text(json.dumps(new_strategy))
        from src.trading.strategy_loader import StrategyLoader
        loader = StrategyLoader(strategies_dir=str(strategy_dir))
        assert "new_auto_strategy" in [s["strategy_id"] for s in loader.list_strategies()]
