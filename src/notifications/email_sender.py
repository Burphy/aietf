"""
Email 發送器
負責發送每日日報與即時交易通知。
使用 Gmail SMTP（需設定 App Password）。
"""
import os
import smtplib
import logging
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Optional

from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)


class EmailSender:
    """Email 發送器（支援 HTML 格式）"""

    def __init__(self):
        self.sender = os.environ.get("EMAIL_SENDER", "")
        self.password = os.environ.get("EMAIL_PASSWORD", "")
        self.recipient = os.environ.get("EMAIL_RECIPIENT", "")
        self.smtp_host = os.environ.get("SMTP_HOST", "smtp.gmail.com")
        self.smtp_port = int(os.environ.get("SMTP_PORT", 587))

    def _send(self, to: str, subject: str, html_body: str) -> bool:
        """實際發送 Email"""
        if not all([self.sender, self.password, to]):
            logger.warning("Email 設定不完整，跳過發送")
            return False
        try:
            msg = MIMEMultipart("alternative")
            msg["From"] = self.sender
            msg["To"] = to
            msg["Subject"] = subject
            msg.attach(MIMEText(html_body, "html", "utf-8"))

            with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                server.ehlo()
                server.starttls()
                server.login(self.sender, self.password)
                server.sendmail(self.sender, to, msg.as_string())

            logger.info(f"Email 發送成功：{subject}")
            return True
        except Exception as e:
            logger.error(f"Email 發送失敗：{e}")
            return False

    def send_daily_report(self, report: dict, recipient: Optional[str] = None) -> bool:
        """發送每日日報"""
        from src.reports.views.email_view import EmailView
        view = EmailView()
        html = view.render(report)
        subject = view.get_subject(report)
        to = recipient or self.recipient
        return self._send(to, subject, html)

    def send_trade_notification(
        self,
        account_id: str,
        symbol: str,
        qty: int,
        side: str,
        price: Optional[float] = None,
        recipient: Optional[str] = None,
    ) -> bool:
        """發送即時交易通知"""
        side_zh = "買入 📈" if side == "buy" else "賣出 📉"
        price_str = f"${price:.2f}" if price else "市價"
        subject = f"🔔 交易通知 [{account_id}] {side_zh} {symbol} {qty} 股"
        html = f"""
        <div style="font-family:Arial;max-width:500px;margin:auto;padding:20px;background:#f5f5f5;">
          <div style="background:white;padding:20px;border-radius:8px;">
            <h2 style="color:#1a237e;">🔔 交易通知</h2>
            <table style="width:100%;font-size:14px;">
              <tr><td><b>帳戶</b></td><td>{account_id}</td></tr>
              <tr><td><b>操作</b></td><td>{side_zh}</td></tr>
              <tr><td><b>股票</b></td><td><b>{symbol}</b></td></tr>
              <tr><td><b>股數</b></td><td>{qty} 股</td></tr>
              <tr><td><b>價格</b></td><td>{price_str}</td></tr>
            </table>
            <p style="color:#e65100;font-size:12px;margin-top:16px;">
              ⚠️ 以上為系統自動執行通知，不構成投資建議。
            </p>
          </div>
        </div>
        """
        to = recipient or self.recipient
        return self._send(to, subject, html)

    def send_risk_alert(self, account_id: str, drawdown_pct: float, recipient: Optional[str] = None) -> bool:
        """發送回撤風險警示"""
        subject = f"⚠️ 風險警示 [{account_id}] 回撤達 {drawdown_pct:.1f}%"
        html = f"""
        <div style="font-family:Arial;max-width:500px;margin:auto;padding:20px;">
          <div style="background:#fff3e0;padding:20px;border-radius:8px;border-left:4px solid #ff9800;">
            <h2 style="color:#e65100;">⚠️ 回撤風險警示</h2>
            <p>帳戶 <b>{account_id}</b> 目前回撤已達 <b style="color:#c62828;">{drawdown_pct:.1f}%</b></p>
            <p>請評估是否需要調整策略或停損。</p>
            <p style="font-size:12px;color:#999;">此為系統自動偵測通知，不構成投資建議。</p>
          </div>
        </div>
        """
        to = recipient or self.recipient
        return self._send(to, subject, html)
