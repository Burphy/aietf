"""
Email View 層
將報告 JSON (Model) 渲染為 HTML Email 格式。
View 層與 Model 層完全分離，Model 不含任何呈現邏輯。
"""
from jinja2 import Template


EMAIL_TEMPLATE = """
<!DOCTYPE html>
<html lang="zh-TW">
<head>
<meta charset="UTF-8">
<style>
  body { font-family: Arial, sans-serif; max-width: 700px; margin: auto; background: #f5f5f5; }
  .container { background: white; padding: 24px; border-radius: 8px; margin: 16px; }
  h1 { color: #1a237e; font-size: 20px; border-bottom: 2px solid #3f51b5; padding-bottom: 8px; }
  h2 { color: #283593; font-size: 16px; margin-top: 20px; }
  .summary-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; margin: 12px 0; }
  .card { background: #e8eaf6; padding: 12px; border-radius: 6px; text-align: center; }
  .card-value { font-size: 20px; font-weight: bold; color: #1a237e; }
  .card-label { font-size: 12px; color: #666; }
  .positive { color: #2e7d32; font-weight: bold; }
  .negative { color: #c62828; font-weight: bold; }
  table { width: 100%; border-collapse: collapse; margin: 12px 0; font-size: 13px; }
  th { background: #3f51b5; color: white; padding: 8px; text-align: left; }
  td { padding: 7px 8px; border-bottom: 1px solid #eee; }
  tr:nth-child(even) { background: #f5f5f5; }
  .disclaimer { background: #fff3e0; padding: 10px; border-radius: 4px; font-size: 12px;
                color: #e65100; margin-top: 20px; border-left: 4px solid #ff9800; }
  .watchlist-cat { display: inline-block; background: #e3f2fd; padding: 4px 8px;
                   border-radius: 4px; margin: 4px 2px; font-size: 13px; }
</style>
</head>
<body>
<div class="container">
  <h1>📊 每日投資日報 — {{ report.report_date }}</h1>
  <p style="color:#666; font-size:13px;">帳戶：{{ report.account_name }} ｜ 策略：{{ report.strategy_id }}</p>

  <!-- 摘要 -->
  <h2>💰 帳戶摘要</h2>
  <div class="summary-grid">
    <div class="card">
      <div class="card-value">${{ "{:,.0f}".format(report.summary.cash) }}</div>
      <div class="card-label">現金</div>
    </div>
    <div class="card">
      <div class="card-value">${{ "{:,.0f}".format(report.summary.portfolio_value) }}</div>
      <div class="card-label">投資組合總值</div>
    </div>
    <div class="card">
      <div class="card-value {% if report.summary.daily_pnl >= 0 %}positive{% else %}negative{% endif %}">
        {{ "+" if report.summary.daily_pnl >= 0 else "" }}${{ "{:,.0f}".format(report.summary.daily_pnl) }}
        ({{ "+" if report.summary.daily_pnl_pct >= 0 else "" }}{{ report.summary.daily_pnl_pct }}%)
      </div>
      <div class="card-label">今日盈虧</div>
    </div>
  </div>

  <!-- 持倉 -->
  {% if report.holdings %}
  <h2>📈 持倉績效</h2>
  <table>
    <tr>
      <th>股票</th><th>股數</th><th>現價</th><th>市值</th>
      <th>今日</th><th>本週</th><th>本月</th><th>本益比</th>
    </tr>
    {% for h in report.holdings %}
    <tr>
      <td><b>{{ h.symbol }}</b></td>
      <td>{{ h.qty|int }}</td>
      <td>${{ "{:.2f}".format(h.current_price) }}</td>
      <td>${{ "{:,.0f}".format(h.market_value) }}</td>
      <td class="{{ 'positive' if h.return_1d_pct >= 0 else 'negative' }}">
        {{ "+" if h.return_1d_pct >= 0 else "" }}{{ h.return_1d_pct }}%</td>
      <td class="{{ 'positive' if h.return_1w_pct >= 0 else 'negative' }}">
        {{ "+" if h.return_1w_pct >= 0 else "" }}{{ h.return_1w_pct }}%</td>
      <td class="{{ 'positive' if h.return_1m_pct >= 0 else 'negative' }}">
        {{ "+" if h.return_1m_pct >= 0 else "" }}{{ h.return_1m_pct }}%</td>
      <td>{{ h.pe_ratio if h.pe_ratio else "N/A" }}</td>
    </tr>
    {% endfor %}
  </table>
  {% else %}
  <p style="color:#999;">目前無持倉</p>
  {% endif %}

  <!-- NASDAQ 前十 -->
  <h2>🏆 NASDAQ 市值前十今日表現</h2>
  <table>
    <tr><th>排名</th><th>股票</th><th>市值(B)</th><th>股價</th><th>今日漲跌</th></tr>
    {% for s in report.nasdaq_top10 %}
    <tr>
      <td>{{ s.rank }}</td>
      <td><b>{{ s.symbol }}</b></td>
      <td>${{ s.market_cap_b }}B</td>
      <td>${{ "{:.2f}".format(s.current_price) }}</td>
      <td class="{{ 'positive' if s.daily_change_pct >= 0 else 'negative' }}">
        {{ "+" if s.daily_change_pct >= 0 else "" }}{{ s.daily_change_pct }}%</td>
    </tr>
    {% endfor %}
  </table>

  <!-- 關注股 -->
  <h2>👁 我的關注股</h2>
  {% for category, stocks in report.watchlist.items() %}
  <p><b>{{ category }}</b>：
  {% for s in stocks %}
    <span class="watchlist-cat">
      {{ s.symbol }}
      <span class="{{ 'positive' if s.return_1d_pct >= 0 else 'negative' }}">
        {{ "+" if s.return_1d_pct >= 0 else "" }}{{ s.return_1d_pct }}%
      </span>
    </span>
  {% endfor %}
  </p>
  {% endfor %}

  <!-- 基準比對 -->
  <h2>📉 基準指數今日表現</h2>
  <p>
    NASDAQ：<span class="{{ 'positive' if report.benchmark.nasdaq_1d_pct >= 0 else 'negative' }}">
      {{ "+" if report.benchmark.nasdaq_1d_pct >= 0 else "" }}{{ report.benchmark.nasdaq_1d_pct }}%</span>
    &nbsp;｜&nbsp;
    S&P500：<span class="{{ 'positive' if report.benchmark.sp500_1d_pct >= 0 else 'negative' }}">
      {{ "+" if report.benchmark.sp500_1d_pct >= 0 else "" }}{{ report.benchmark.sp500_1d_pct }}%</span>
  </p>

  <div class="disclaimer">⚠️ {{ report.disclaimer }}</div>
</div>
</body>
</html>
"""


class EmailView:
    """將報告 JSON 渲染為 HTML Email"""

    def render(self, report: dict) -> str:
        """返回完整 HTML Email 字串"""
        template = Template(EMAIL_TEMPLATE)
        return template.render(report=_DictObj(report))

    def get_subject(self, report: dict) -> str:
        """生成 Email 主旨"""
        date_str = report.get("report_date", "")
        pnl = report.get("summary", {}).get("daily_pnl", 0)
        pnl_pct = report.get("summary", {}).get("daily_pnl_pct", 0)
        sign = "+" if pnl >= 0 else ""
        emoji = "📈" if pnl >= 0 else "📉"
        return f"{emoji} 投資日報 {date_str} ｜今日盈虧 {sign}${pnl:,.0f} ({sign}{pnl_pct}%)"


class _DictObj:
    """將巢狀 dict 轉換為可用點記號存取的物件"""
    def __init__(self, d):
        for k, v in d.items():
            if isinstance(v, dict):
                setattr(self, k, _DictObj(v))
            elif isinstance(v, list):
                setattr(self, k, [_DictObj(i) if isinstance(i, dict) else i for i in v])
            else:
                setattr(self, k, v)
