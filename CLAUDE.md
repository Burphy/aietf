# CLAUDE.md — 專案記憶文件

> 本文件讓 AI（Claude）或新開發者在接手時，可以快速了解整個專案的設計決策與重點。

---

## 🎯 專案目標
幫助一般投資人建立一套全自動的美股追蹤、分析、交易與通知系統，以 Alpaca API 為核心，搭配 Streamlit Dashboard 與 Email 通知，讓使用者每天收到清楚的投資日報。

---

## 🔑 最重要的設計決策

| 決策 | 說明 |
|------|------|
| 策略用 JSON 描述 | 新增策略只需新增 JSON 檔，不需改 Python |
| 報告 Model-View 分離 | JSON 為 Model，Email/HTML 為 View |
| 每帳戶同時只能用一個策略 | 可切換，但不可同時執行多策略 |
| 只買整數股 | `shares = floor(allocation / price)` |
| 每檔股票各佔 10% | 前十名均等分配 |
| 再平衡觸發點 | 新資金進入 或 每月 1 日 |
| 測試先行 | 每 Phase 測試通過才開發下一 Phase |
| GitHub Actions 驅動 | 所有自動化（交易、報告、Email）皆由此觸發 |

---

## 📁 關鍵檔案位置

| 檔案 | 用途 |
|------|------|
| `accounts/accounts.json` | 所有帳戶 API 設定 |
| `accounts/account_strategies.json` | 帳戶⇔策略對應 |
| `strategies/*.json` | 各種交易策略定義 |
| `strategies/_schema.json` | 策略 JSON 格式規範 |
| `src/trading/engine.py` | 核心交易執行邏輯 |
| `src/reports/models/report_generator.py` | 日報生成（Model 層）|
| `src/dashboard/app.py` | Streamlit 主程式 |
| `.github/workflows/daily_trading.yml` | 每日自動交易 |
| `.github/workflows/daily_report.yml` | 每日報告 + Email |
| `reports/history/` | 歷史報告存檔（JSON）|

---

## 🔄 每日自動化流程

```
美東 09:35（開盤 5 分鐘後）
  ↓ GitHub Actions: daily_trading.yml
  ↓ 走過所有帳戶 → 載入策略 → 執行買賣 → 即時通知

台灣時間 06:00（UTC 22:00）
  ↓ GitHub Actions: daily_report.yml
  ↓ 生成 JSON 報告 → 儲存 history → 發送 Email
```

---

## 📊 Dashboard 重點

- Streamlit app，主要頁面：總覽、持倉、前十分析、關注股、歷史報告
- NAV 與回撤圖可與 NASDAQ / S&P500 勾選比對
- 支援多帳戶切換

---

## ⚠️ 開發注意事項

1. **絕對不要** hardcode API Key，一律用環境變數或 GitHub Secrets
2. 所有金融數據僅供參考，**輸出時必須加上免責聲明**
3. 交易前確認市場是否開盤（避免休市下單失敗）
4. Paper Trading 測試充分後才可切換 Live
5. 每個 Phase 要跑過所有 Test Cases 才能進下一 Phase

---

## 🧩 擴充方式

### 新增策略
1. 在 `strategies/` 新增 JSON 檔案
2. 確保符合 `strategies/_schema.json` 格式
3. 在 `accounts/account_strategies.json` 指定帳戶使用此策略
4. **不需要修改任何 Python 程式碼**

### 新增帳戶
1. 在 `accounts/accounts.json` 新增帳戶資訊
2. 在 `accounts/account_strategies.json` 設定對應策略
3. GitHub Actions 會自動納入新帳戶

---

## 🔗 相關連結

- Alpaca Paper API：https://paper-api.alpaca.markets/v2
- Alpaca Dashboard：https://app.alpaca.markets
- 專案詳細計劃：`PROJECT_PLAN.md`
