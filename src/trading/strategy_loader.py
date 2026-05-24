"""
策略載入器
從 strategies/*.json 讀取策略，並根據 _schema.json 驗證格式。
新增策略只需新增 JSON 檔，不需修改 Python 程式碼。
"""
import json
import logging
from pathlib import Path
from typing import Dict, Optional

import jsonschema
from src.config.settings import find_repo_root

logger = logging.getLogger(__name__)

_REPO_ROOT = find_repo_root()
STRATEGIES_DIR = _REPO_ROOT / "strategies"
ACCOUNTS_DIR   = _REPO_ROOT / "accounts"


class StrategyLoader:
    """
    JSON 策略載入器。
    自動掃描 strategies/ 資料夾，載入所有策略並進行 Schema 驗證。
    """

    def __init__(self, strategies_dir: Optional[str] = None):
        self.strategies_dir = Path(strategies_dir or STRATEGIES_DIR)
        self._schema = self._load_schema()
        self._strategies: Dict[str, dict] = {}
        self._account_strategies: Dict[str, str] = {}
        self._load_all_strategies()
        self._load_account_mappings()

    def _load_schema(self) -> dict:
        schema_path = self.strategies_dir / "_schema.json"
        if not schema_path.exists():
            logger.warning("找不到策略 Schema 檔案，跳過驗證")
            return {}
        with open(schema_path, "r", encoding="utf-8") as f:
            return json.load(f)

    def _load_all_strategies(self):
        """掃描並載入所有策略 JSON（排除 _schema.json）"""
        for path in self.strategies_dir.glob("*.json"):
            if path.name.startswith("_"):
                continue
            try:
                with open(path, "r", encoding="utf-8") as f:
                    strategy = json.load(f)
                self._validate(strategy)
                sid = strategy["strategy_id"]
                self._strategies[sid] = strategy
                logger.info(f"策略載入成功：{sid}")
            except Exception as e:
                logger.error(f"策略載入失敗 [{path.name}]：{e}")

    def _validate(self, strategy: dict):
        """使用 JSON Schema 驗證策略格式"""
        if self._schema:
            jsonschema.validate(instance=strategy, schema=self._schema)

    def _load_account_mappings(self):
        """載入帳戶與策略的對應關係"""
        mapping_path = ACCOUNTS_DIR / "account_strategies.json"
        if not mapping_path.exists():
            return
        with open(mapping_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        for m in data.get("mappings", []):
            if m.get("enabled", True):
                self._account_strategies[m["account_id"]] = m["strategy_id"]

    # ──────────────────────────── 公開 API ────────────────────────────

    def get_strategy(self, strategy_id: str) -> dict:
        """取得指定策略"""
        if strategy_id not in self._strategies:
            raise ValueError(f"策略不存在：{strategy_id}")
        return self._strategies[strategy_id]

    def get_strategy_for_account(self, account_id: str) -> dict:
        """根據帳戶 ID 取得對應策略"""
        strategy_id = self._account_strategies.get(account_id)
        if not strategy_id:
            raise ValueError(f"帳戶 {account_id} 未設定策略")
        return self.get_strategy(strategy_id)

    def assign_strategy(self, account_id: str, strategy_id: str):
        """為帳戶指定策略（執行期切換）"""
        if strategy_id not in self._strategies:
            raise ValueError(f"策略不存在：{strategy_id}")
        self._account_strategies[account_id] = strategy_id
        logger.info(f"帳戶 {account_id} 切換策略至：{strategy_id}")

    def list_strategies(self) -> list:
        return [
            {"strategy_id": sid, "name": s["strategy_name"], "version": s.get("version", "1.0.0")}
            for sid, s in self._strategies.items()
        ]
