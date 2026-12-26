from datetime import datetime

from sqlalchemy import String, DateTime, Boolean, Integer
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class PasswordResetCode(Base):
    """密码找回邮箱验证码记录"""

    __tablename__ = "password_reset_codes"
    __table_args__ = {"comment": "密码找回验证码表"}

    email: Mapped[str] = mapped_column(
        String(50), index=True, nullable=False, comment="接收验证码的邮箱"
    )
    code_hash: Mapped[str] = mapped_column(
        String(128), nullable=False, comment="验证码的 SHA-256 摘要（不存明文）"
    )
    expires_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, comment="验证码过期时间"
    )
    used: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False, comment="是否已被使用"
    )
    attempts: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False, comment="校验错误次数"
    )
    request_ip: Mapped[str | None] = mapped_column(
        String(50), nullable=True, comment="请求发送时的客户端 IP"
    )
