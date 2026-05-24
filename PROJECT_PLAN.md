# 🚀 Alpaca 全自動美股交易系統 — 軟體開發專案計劃

> ⚠️ 免責聲明：本系統所有內容僅供資訊整理與研究參考，不構成任何投資建議。投資有風險，請自行評估。

---

## 📌 專案概覽

| 項目 | 說明 |
|------|------|
| 專案名稱 | Alpaca 全自動美股監控與交易系統 |
| 語言 | Python 3.11+ |
| 主要平台 | Alpaca Markets (paper-api / live-api) |
| Dashboard | Streamlit |
| 自動化 | GitHub Actions |
| 報告格式 | JSON (Model) + HTML/Email (View) |
| 策略描述 | JSON（新增策略不需改 Python 程式碼） |
| 支援帳戶 | 多帳戶（每帳戶同時只能使用一策略） |
| 通知方式 | Email（每日上午 6:00 發送）|

---

## 🗂️ 專案目錄結構

```
alpaca-trading-system/
├── .github/
│   └── workflows/
│       ├── daily_trading.yml        # 每日交易執行（走過所有帳戶）
│       └── daily_report.yml         # 每日報告生成與 Email 發送
├── accounts/
│   ├── accounts.json                # 帳戶清單與 API 設定
│   └── account_strategies.json      # 帳戶對應策略設定
├── strategies/
│   ├── _schema.json                 # 策略 JSON Schema 定義
│   ├── momentum_top10.json          # 動能策略（前十強）
│   └── conservative.json            # 保守策略範例
├── src/
│   ├── alpaca/
│   │   ├── client.py                # Alpaca API 連線封裝
│   │   └── account_manager.py       # 多帳戶管理
│   ├── trading/
│   │   ├── engine.py                # 交易執行引擎
│   │   ├── strategy_loader.py       # JSON 策略載入器
│   │   └── rebalancer.py            # 再平衡邏輯
│   ├── data/
│   │   ├── market_data.py           # 股價、歷史資料取得
│   │   ├── nasdaq_top10.py          # NASDAQ 市值前十分析
│   │   └── pe_ratio.py              # 本益比計算
│   ├── reports/
│   │   ├── models/
│   │   │   ├── report_schema.json   # 報告 JSON Schema
│   │   │   └── report_generator.py  # 報告資料生成（Model）
│   │   └── views/
│   │       ├── email_view.py        # Email 呈現（View）
│   │       └── html_view.py         # HTML 呈現（View）
│   ├── dashboard/
│   │   └── app.py                   # Streamlit Dashboard
│   └── notifications/
│       └── email_sender.py          # Email 發送器
├── reports/
│   └── history/                     # 歷史報告存檔（JSON）
│       └── YYYY-MM-DD/
│           └── {account_id}_report.json
├── tests/
│   ├── phase1/                      # 各階段測試
│   ├── phase2/
│   └── ...
├── CLAUDE.md                        # 專案記憶文件（快速上手）
├── README.md
└── requirements.txt
```

---

## 📐 策略 JSON 格式設計

新增策略只需在 `strategies/` 資料夾新增 JSON 檔案，**不需修改 Python 程式碼**。

```json
{
  "strategy_id": "momentum_top10",
  "strategy_name": "NASDAQ 動能前十策略",
  "version": "1.0.0",
  "description": "每日買入 NASDAQ 市值前十檔股票，各佔總資金 10%",
  "universe": "NASDAQ_TOP10_MARKET_CAP",
  "allocation_per_stock": 0.10,
  "max_positions": 10,
  "buy_whole_shares_only": true,
  "rebalance_triggers": ["monthly_first_day", "new_funds_detected"],
  "entry_rules": [
    {
      "indicator": "market_cap_rank",
      "operator": "<=",
      "value": 10
    }
  ],
  "exit_rules": [
    {
      "indicator": "market_cap_rank",
      "operator": ">",
      "value": 10
    }
  ],
  "risk_management": {
    "stop_loss_pct": null,
    "take_profit_pct": null,
    "max_drawdown_alert_pct": 15
  },
  "notifications": {
    "on_trade": true,
    "daily_report": true,
    "report_time": "06:00"
  }
}
```

---

## 📋 報告 JSON Model 格式

```json
{
  "report_date": "2025-05-24",
  "account_id": "PKN7G4EMIFON2CZEOORL2MBEPJ",
  "account_name": "Burphy Paper",
  "strategy_id": "momentum_top10",
  "summary": {
    "cash": 100000.00,
    "portfolio_value": 100000.00,
    "daily_pnl": 0.00,
    "daily_pnl_pct": 0.00,
    "nav": 100000.00,
    "max_drawdown_pct": 0.00
  },
  "holdings": [
    {
      "symbol": "AAPL",
      "shares": 10,
      "avg_cost": 189.50,
      "current_price": 192.30,
      "market_value": 1923.00,
      "unrealized_pnl": 28.00,
      "return_1d_pct": 0.5,
      "return_1w_pct": 2.1,
      "return_1m_pct": 5.3,
      "pe_ratio": 28.5
    }
  ],
  "nasdaq_top10": [...],
  "watchlist": {
    "category_1": [...],
    "category_2": [...],
    "category_3": [...]
  },
  "trades_today": [],
  "benchmark": {
    "nasdaq_1d_pct": 0.3,
    "sp500_1d_pct": 0.2
  }
}
```

---

## 🏗️ 開發階段規劃

---

### ✅ Phase 1：基礎建設與多帳戶管理
**目標**：建立系統骨架，確保所有帳戶可正常連線與讀取資料。

#### 開發項目
- [ ] 專案結構初始化
- [ ] Alpaca API Client 封裝（支援 paper / live 切換）
- [ ] 多帳戶設定讀取（`accounts.json`）
- [ ] 帳戶資料查詢：現金、持倉、帳戶狀態
- [ ] 環境變數管理（API Key 安全儲存）

#### 測試案例（Test Cases）
```
TC1-01: 正確帳戶可連線並取得現金餘額
TC1-02: 錯誤 API Key 應返回清楚錯誤訊息
TC1-03: 多帳戶同時查詢，各自返回正確資料
TC1-04: Paper 與 Live 環境切換不互相干擾
TC1-05: accounts.json 格式錯誤時系統不崩潰
```

---

### ✅ Phase 2：策略引擎（JSON 驅動）
**目標**：實作 JSON 策略載入器，確保策略可正確解析與執行。

#### 開發項目
- [ ] 策略 JSON Schema 定義
- [ ] 策略載入器（`strategy_loader.py`）
- [ ] 帳戶⇔策略對應管理（`account_strategies.json`）
- [ ] 策略切換機制（同一帳戶可更換策略）
- [ ] 策略驗證器（格式錯誤時提示）

#### 測試案例
```
TC2-01: 載入合法策略 JSON 成功
TC2-02: 缺少必要欄位的策略 JSON 應拋出驗證錯誤
TC2-03: 帳戶 A 切換策略後，舊策略不再執行
TC2-04: 同一帳戶同時只能對應一個策略
TC2-05: 新增策略 JSON 無需修改 Python 即可使用
```

---

### ✅ Phase 3：交易引擎與再平衡
**目標**：實作自動下單、整數股買賣、再平衡邏輯。

#### 開發項目
- [ ] 交易執行引擎（`engine.py`）
- [ ] 整數股計算（向下取整，不買零股）
- [ ] 10% 均等資金分配邏輯
- [ ] 再平衡觸發：新資金進入 / 每月初
- [ ] 交易即時通知（Email / 記錄）
- [ ] GitHub Actions Workflow：`daily_trading.yml`
  - 依序走過所有帳戶
  - 根據各帳戶選定策略執行買賣

#### 再平衡規則
| 觸發條件 | 動作 |
|---------|------|
| 新資金進入偵測 | 立即再平衡 |
| 每月 1 日 | 重新計算並再平衡 |
| 手動觸發 | GitHub Actions 手動執行 |

#### 測試案例
```
TC3-01: 可用資金 $10,000，持股 10 檔，各分配 $1,000（整數股）
TC3-02: 股價 $157.3 → 買入 6 股（$943.8），不超出分配額
TC3-03: 偵測到新資金後自動觸發再平衡
TC3-04: 每月 1 日再平衡被正確執行
TC3-05: 交易成功後即時發送通知
TC3-06: GitHub Actions 走完所有帳戶無中斷
TC3-07: 市場休市時不執行下單
```

---

### ✅ Phase 4：市場資料與分析
**目標**：取得股價、本益比、NASDAQ 前十、績效計算。

#### 開發項目
- [ ] 即時股價與歷史資料（`market_data.py`）
- [ ] NASDAQ 市值前十分析（`nasdaq_top10.py`）
- [ ] 本益比計算（`pe_ratio.py`）
- [ ] 個股績效計算：1日、1週、1月報酬率
- [ ] NAV（淨資產價值）計算
- [ ] 回撤（Drawdown）計算
- [ ] 基準比對：NASDAQ、S&P500

#### 測試案例
```
TC4-01: 取得 AAPL 即時股價
TC4-02: 計算 AAPL 1日/1週/1月報酬率正確
TC4-03: NASDAQ 市值前十清單每日更新
TC4-04: PE Ratio 計算值與公開資料誤差 < 5%
TC4-05: NAV 計算正確（含現金 + 持倉市值）
TC4-06: Drawdown 計算：從高點回落百分比正確
TC4-07: NASDAQ / S&P500 指數資料正確取得
```

---

### ✅ Phase 5：報告系統（Model-View 分離）
**目標**：每日報告以 JSON 儲存（Model），呈現層獨立（View）。

#### 開發項目
- [ ] 報告 JSON Schema 定義
- [ ] 報告生成器（`report_generator.py`）
- [ ] 歷史報告儲存（`reports/history/YYYY-MM-DD/`）
- [ ] 歷史報告查詢 API
- [ ] Email View（`email_view.py`）
- [ ] HTML View（`html_view.py`）
- [ ] GitHub Actions Workflow：`daily_report.yml`

#### 測試案例
```
TC5-01: 每日報告 JSON 符合 Schema 格式
TC5-02: 報告正確儲存至 history 資料夾
TC5-03: 可查詢指定日期歷史報告
TC5-04: Email View 正確渲染 JSON Model
TC5-05: HTML View 與 Email View 內容一致
TC5-06: GitHub Actions 觸發報告生成成功
TC5-07: 多帳戶各自生成獨立報告
```

---

### ✅ Phase 6：Streamlit Dashboard
**目標**：建立視覺化儀錶板，呈現所有關鍵資訊。

#### 儀錶板功能
| 區塊 | 內容 |
|------|------|
| 頂部摘要 | 現金水位、總市值、今日盈虧、帳戶狀態 |
| 持倉清單 | 股票名稱、股數、成本、現價、1D/1W/1M 報酬、PE Ratio |
| NAV 折線圖 | 含 NASDAQ / S&P500 基準線（可勾選顯示）|
| 回撤圖 | 從高點回撤百分比，含 NASDAQ / S&P500 對比 |
| NASDAQ 前十 | 市值前十分析，視覺化排名與漲跌 |
| 關注股清單 | 三大類別自訂關注股 |
| 歷史報告查詢 | 日期選擇器，瀏覽歷史 JSON 報告 |

#### 測試案例
```
TC6-01: Dashboard 啟動無錯誤
TC6-02: 多帳戶切換選單正常運作
TC6-03: NAV 圖表含 NASDAQ/S&P500 勾選功能
TC6-04: 持倉表格資料與 API 一致
TC6-05: 回撤圖正確顯示歷史最大回撤
TC6-06: 三大關注類別股票正確顯示
TC6-07: 歷史報告查詢返回正確 JSON
```

---

### ✅ Phase 7：Email 通知系統
**目標**：每日 6:00 發送日報，交易即時通知。

#### 通知類型
| 類型 | 時機 | 內容 |
|------|------|------|
| 每日日報 | 每天 06:00 | 帳戶摘要、持倉狀況、前十分析、三大關注股 |
| 交易通知 | 交易發生時 | 買入/賣出股票、數量、價格、原因 |
| 風險警示 | 回撤 > 設定值 | 回撤超標警告 |

#### Email 日報內容
```
📊 每日投資日報 - 2025/05/24

💰 帳戶摘要
現金：$85,000 | 總市值：$100,500 | 今日盈虧：+$500 (+0.5%)

📈 持倉績效
AAPL   | 10股 | 今日 +0.5% | 本週 +2.1% | 本月 +5.3% | PE: 28.5
MSFT   | 8股  | 今日 -0.3% | 本週 +1.8% | 本月 +4.2% | PE: 35.2
...

🏆 NASDAQ 市值前十今日表現
1. AAPL  +0.5%   2. MSFT  -0.3%   3. NVDA  +1.2%  ...

👁 我的關注股
[科技類] TSLA +1.1% | AMD +0.8%
[醫療類] JNJ -0.2% | PFE +0.3%
[能源類] XOM +0.5% | CVX +0.1%

⚠️ 以上內容僅供參考，不構成投資建議。
```

#### 測試案例
```
TC7-01: Email 在每天 06:00 準時發送（GitHub Actions）
TC7-02: Email 內容與當日報告 JSON 一致
TC7-03: 交易發生後 5 分鐘內發送通知
TC7-04: 回撤超標時發送警示 Email
TC7-05: Email 格式在主流郵件客戶端正確顯示
```

---

### ✅ Phase 8：GitHub Actions 整合
**目標**：所有自動化流程由 GitHub Actions 驅動。

#### Workflow 設計

**`daily_trading.yml`**（每日交易）
```yaml
# 觸發：每個交易日 14:35 UTC（美東 09:35，開盤 5 分鐘後）
schedule: "35 14 * * 1-5"

steps:
  1. 讀取所有帳戶清單
  2. 依序走過每個帳戶
  3. 載入該帳戶對應策略
  4. 執行策略：分析 → 下單 → 再平衡判斷
  5. 記錄交易結果
  6. 發送即時交易通知
```

**`daily_report.yml`**（每日報告）
```yaml
# 觸發：每天 22:00 UTC（台灣時間 06:00）
schedule: "0 22 * * *"

steps:
  1. 走過所有帳戶
  2. 生成當日報告 JSON（Model）
  3. 儲存至 reports/history/
  4. 渲染 Email View
  5. 發送每日日報 Email
```

#### 測試案例
```
TC8-01: Workflow 在正確時間自動觸發
TC8-02: 走過三個帳戶，各自獨立執行不互相影響
TC8-03: 某帳戶失敗不影響其他帳戶繼續執行
TC8-04: 報告 JSON 正確 commit 到 history 資料夾
TC8-05: Secrets 安全存放，不外洩在 log 中
```

---

### ✅ Phase 9：文件與專案記憶
**目標**：確保專案可快速移交，任何人都能接手繼續開發。

#### 文件清單
- `CLAUDE.md`：專案記憶文件（AI 協作快速上手）
- `README.md`：使用者操作指南
- `CONTRIBUTING.md`：開發者貢獻指南
- `strategies/_schema.json`：策略 JSON 完整說明

---

## 📅 開發時程估算

| 階段 | 預估工時 | 里程碑 |
|------|---------|--------|
| Phase 1：基礎建設 | 3 天 | 多帳戶連線成功 |
| Phase 2：策略引擎 | 2 天 | JSON 策略可載入執行 |
| Phase 3：交易引擎 | 5 天 | 自動下單 + 再平衡運作 |
| Phase 4：市場資料 | 3 天 | 股價/PE/前十分析完成 |
| Phase 5：報告系統 | 3 天 | 日報 JSON 生成並儲存 |
| Phase 6：Dashboard | 5 天 | Streamlit 完整呈現 |
| Phase 7：Email 通知 | 2 天 | 定時日報 + 即時通知 |
| Phase 8：GitHub Actions | 2 天 | 全自動化流程上線 |
| Phase 9：文件 | 1 天 | 完整文件交付 |
| **合計** | **~26 天** | **系統完整上線** |

---

## 🛠️ 技術棧

| 類別 | 套件 |
|------|------|
| 交易 API | `alpaca-trade-api`, `alpaca-py` |
| 資料分析 | `pandas`, `numpy` |
| 市場資料 | `yfinance`, `alpaca-py` |
| Dashboard | `streamlit`, `plotly` |
| Email | `smtplib`, `email`, `jinja2` |
| 排程 | GitHub Actions |
| 測試 | `pytest`, `pytest-mock` |
| 設定管理 | `python-dotenv`, `pydantic` |
| JSON 驗證 | `jsonschema` |

---

## 🔐 安全性原則

1. API Key / Secret 一律存放於 GitHub Secrets，**絕不 hardcode**
2. 帳戶設定檔不含敏感資訊
3. 報告歷史儲存為私有 repo
4. Email 密碼使用 App Password 而非帳戶密碼

---

## ⚠️ 投資風險提醒

> 本系統為自動化資訊整理工具，**不構成投資建議**。
> - 過去績效不代表未來表現
> - 美股投資涉及匯率風險
> - 自動化系統仍可能因 API 異常或網路問題導致執行失敗
> - 建議先以 Paper Trading 帳戶充分測試後，再考慮實盤操作
