# 🚀 Streamlit Cloud 部署指南

本 Dashboard 可部署至 **Streamlit Community Cloud（免費）**，不需要任何本機環境。

---

## 一、部署步驟

### 1. Fork / 連結 GitHub Repo

前往 [share.streamlit.io](https://share.streamlit.io)，登入並選擇：
- Repository：`Burphy/aietf`
- Branch：`master`
- Main file path：`streamlit_app.py`

### 2. 設定 Secrets

點擊 **Advanced settings > Secrets**，貼入以下 TOML：

```toml
# Alpaca 帳戶憑證（格式：accounts.<account_id>）
[accounts.burphy_paper]
api_key    = "你的 Alpaca API Key"
secret_key = "你的 Alpaca Secret Key"

# Email 通知設定
EMAIL_SENDER    = "your_email@gmail.com"
EMAIL_PASSWORD  = "your_gmail_app_password"
EMAIL_RECIPIENT = "your_email@gmail.com"
SMTP_HOST       = "smtp.gmail.com"
SMTP_PORT       = "587"
```

> **Gmail App Password 申請：**
> Google 帳戶 → 安全性 → 兩步驟驗證 → 應用程式密碼

### 3. 點擊 Deploy

部署完成後會取得一個公開 URL，例如：
`https://burphy-aietf.streamlit.app`

---

## 二、GitHub Secrets 設定（用於 Actions）

在 GitHub Repo → Settings → Secrets and variables → Actions：

| Secret 名稱 | 說明 |
|------------|------|
| `ALPACA_API_KEY_BURPHY_PAPER` | Alpaca API Key |
| `ALPACA_SECRET_KEY_BURPHY_PAPER` | Alpaca Secret Key |
| `EMAIL_SENDER` | Gmail 帳號 |
| `EMAIL_PASSWORD` | Gmail App Password |
| `EMAIL_RECIPIENT` | 收件人 Email |

---

## 三、本機測試

```bash
# 1. 安裝依賴
pip install -r requirements.txt

# 2. 複製 secrets 範本
cp .streamlit/secrets.toml.example .streamlit/secrets.toml
# 編輯 .streamlit/secrets.toml 填入真實值

# 3. 執行 Dashboard
streamlit run streamlit_app.py

# 4. 執行測試
pytest tests/phase9/ -v          # 雲端就緒測試
pytest tests/ -v --ignore=tests/phase9  # 所有其他測試
```

---

## 四、自動化流程說明

| 觸發條件 | Workflow | 說明 |
|---------|---------|------|
| 每日 14:35 UTC（美東 09:35）| `daily_trading.yml` | 自動交易 |
| 每日 22:00 UTC（台灣 06:00）| `daily_report.yml` | 生成報告 + 發送 Email |
| 報告 commit 後 | Streamlit Cloud 自動重部署 | Dashboard 更新 |

---

## 五、新增帳戶

1. 在 `accounts/accounts.json` 新增帳戶 JSON
2. 在 Streamlit Cloud Secrets 新增：
   ```toml
   [accounts.新帳戶id]
   api_key    = "..."
   secret_key = "..."
   ```
3. 在 GitHub Secrets 新增：
   `ALPACA_API_KEY_新帳戶ID` / `ALPACA_SECRET_KEY_新帳戶ID`

---

## 六、架構說明

```
使用者瀏覽器
    ↕ HTTPS
Streamlit Community Cloud（自動部署，每次 git push 更新）
    ├── 即時資料：Alpaca API（雲端）+ yfinance（公開）
    └── 歷史報告：reports/history/（GitHub Actions 每日 commit）

GitHub Actions（定時執行）
    ├── daily_trading.yml → Alpaca 下單
    └── daily_report.yml → 生成 JSON 報告 → 發送 Email → commit 報告
```
