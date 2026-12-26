"""邮件发送工具。

使用 Python 标准库 smtplib，无需额外依赖。
在 config 中配置以下项后即可真实发送邮件（以 QQ 邮箱为例）：
    SMTP_HOST=smtp.qq.com
    SMTP_PORT=465
    SMTP_SECURITY=ssl
    SMTP_USER=your_account@qq.com
    SMTP_PASSWORD=邮箱授权码（不是登录密码）
    SMTP_FROM=your_account@qq.com

未完整配置时 is_smtp_configured() 返回 False，由业务层把验证码输出到日志，
并可通过 RESET_CODE_ECHO=true 在开发环境接口响应中回显。
"""

import smtplib
import ssl
from email.message import EmailMessage

from app.config import settings


def is_smtp_configured() -> bool:
    return bool(
        settings.SMTP_HOST
        and settings.SMTP_USER
        and settings.SMTP_PASSWORD
    )


def _build_message(to_email: str, code: str, expire_minutes: int) -> EmailMessage:
    msg = EmailMessage()
    msg["Subject"] = "【PapperShare】密码找回验证码"
    msg["From"] = settings.SMTP_FROM or settings.SMTP_USER
    msg["To"] = to_email
    msg.set_content(
        f"你正在找回 PapperShare 账号密码，验证码为：{code}\n"
        f"验证码 {expire_minutes} 分钟内有效，请勿泄露给他人。\n"
        "如果这不是你本人的操作，请忽略本邮件。"
    )
    msg.add_alternative(
        f"""\
<div style="font-family:Arial,'Microsoft YaHei',sans-serif;color:#333;">
  <h2 style="color:#5b6ee1;">PapperShare 密码找回</h2>
  <p>你正在找回账号密码，请使用以下验证码完成重置：</p>
  <p style="font-size:28px;font-weight:bold;letter-spacing:6px;color:#5b6ee1;
            background:#f2f4ff;padding:14px 20px;border-radius:8px;
            display:inline-block;">{code}</p>
  <p style="color:#888;font-size:13px;">
    验证码 {expire_minutes} 分钟内有效，请勿泄露给他人。<br/>
    如果这不是你本人的操作，请忽略本邮件，你的密码不会被修改。
  </p>
</div>
""",
        subtype="html",
    )
    return msg


def send_reset_code_email(to_email: str, code: str) -> None:
    """发送密码找回验证码邮件；失败时抛出异常由业务层处理。"""
    if not is_smtp_configured():
        raise RuntimeError("SMTP 未配置，无法发送邮件")

    message = _build_message(to_email, code, settings.RESET_CODE_EXPIRE_MINUTES)
    security = (settings.SMTP_SECURITY or "ssl").lower()
    timeout = 15

    if security == "ssl":
        context = ssl.create_default_context()
        with smtplib.SMTP_SSL(
            settings.SMTP_HOST, settings.SMTP_PORT, context=context, timeout=timeout
        ) as server:
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.send_message(message)
    else:
        with smtplib.SMTP(
            settings.SMTP_HOST, settings.SMTP_PORT, timeout=timeout
        ) as server:
            if security == "starttls":
                server.starttls(context=ssl.create_default_context())
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.send_message(message)
