from datetime import datetime, timedelta
import logging
import secrets

from app.common.exception import BusinessException
from app.config import settings
from app.schemas.user import UserLogin, UserRegister
from sqlalchemy.orm import Session
from app.models.user import User
from app.models.password_reset import PasswordResetCode
from app.schemas.user import UserResponse
from app.utils.password import hash_password, verify_password
from app.utils.jwt import create_access_token
from app.utils.email import (
    validate_email_format,
    ensure_email_available,
    get_user_by_email,
)
from app.utils.mailer import is_smtp_configured, send_reset_code_email

logger = logging.getLogger("password_reset")


def login(data: UserLogin, db: Session):
    # 根据账号查询数据库
    user = db.query(User).filter(data.username == User.username).first()
    # 判断账号密码
    if not user or not verify_password(data.password, user.password):
        raise BusinessException(message="账号或密码错误")
    # 判断账号状态
    if user.status != 1:
        raise BusinessException(message="账号被封禁")
    # 创建token
    token = create_access_token(user.id)
    # 返回信息
    return {"token": token, "user": UserResponse.model_validate(user)}


def register(data: UserRegister, db: Session):
    # 邮箱为可选项，但填写时必须格式合法且未被其他账号占用
    email = validate_email_format(data.email)
    ensure_email_available(db, email)

    user = db.query(User).filter(data.username == User.username).first()
    if user:
        raise BusinessException(message="账号已存在")
    user_model = User(
        username=data.username,
        password=hash_password(data.password),
        name=data.name,
        role="user",
        status=1,
        email=email,
    )
    db.add(user_model)
    db.commit()
    db.refresh(user_model)


def _generate_code() -> str:
    """生成 6 位数字验证码（使用密码学安全随机源）。"""
    return f"{secrets.randbelow(1_000_000):06d}"


def _hash_code(code: str, email: str) -> str:
    """验证码不落明文，结合邮箱与服务端密钥做 SHA-256 摘要。"""
    import hashlib

    raw = f"{email.strip().lower()}:{code}:{settings.JWT_SECRET_KEY}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def send_reset_code(db: Session, email_raw: str | None, request_ip: str | None = None):
    """发送密码找回验证码。

    流程：校验邮箱格式 -> 确认邮箱已绑定正常状态账号 -> 60s 发送频率限制
    -> 生成验证码并发送邮件（未配置 SMTP 时打印日志 / 按配置回显）。
    """
    email = validate_email_format(email_raw)
    if not email:
        raise BusinessException(message="请输入注册时绑定的邮箱")

    user = get_user_by_email(db, email)
    if not user:
        raise BusinessException(message="该邮箱尚未绑定账号，请确认后重试")
    if user.status != 1:
        raise BusinessException(message="账号已被封禁，无法找回密码，请联系管理员")

    now = datetime.now()
    latest = (
        db.query(PasswordResetCode)
        .filter(PasswordResetCode.email == email)
        .order_by(PasswordResetCode.id.desc())
        .first()
    )
    if latest is not None:
        elapsed = (now - latest.create_time).total_seconds()
        if elapsed < settings.RESET_CODE_RESEND_SECONDS:
            remain = int(settings.RESET_CODE_RESEND_SECONDS - elapsed) + 1
            raise BusinessException(message=f"验证码发送过于频繁，请 {remain} 秒后再试")

    code = _generate_code()

    # 配置了 SMTP 时先发送，发送失败则不落库，避免失败请求占用发送频率
    if is_smtp_configured():
        try:
            send_reset_code_email(email, code)
        except Exception:
            logger.exception("密码找回验证码邮件发送失败: email=%s", email)
            raise BusinessException(message="验证码邮件发送失败，请稍后重试或联系管理员")
    else:
        logger.warning(
            "SMTP 未配置，密码找回验证码（开发模式）: email=%s, code=%s", email, code
        )

    record = PasswordResetCode(
        email=email,
        code_hash=_hash_code(code, email),
        expires_at=now + timedelta(minutes=settings.RESET_CODE_EXPIRE_MINUTES),
        used=False,
        attempts=0,
        request_ip=request_ip,
    )
    db.add(record)
    db.commit()

    result = {"sent": is_smtp_configured(), "dev_mode": not is_smtp_configured()}
    # 仅在显式开启（本地开发 / 演示）时由接口返回验证码，生产环境必须关闭
    if not is_smtp_configured() and settings.RESET_CODE_ECHO:
        result["dev_code"] = code
    return result


def reset_password(
    db: Session, email_raw: str | None, code: str | None, new_password: str | None
):
    """校验验证码并重置密码。"""
    email = validate_email_format(email_raw)
    if not email:
        raise BusinessException(message="请输入注册时绑定的邮箱")

    code = (code or "").strip()
    if not (code.isdigit() and len(code) == 6):
        raise BusinessException(message="验证码为 6 位数字，请检查后重新输入")

    if not new_password or len(new_password) < 6:
        raise BusinessException(message="新密码长度至少 6 位")

    user = get_user_by_email(db, email)
    if not user:
        raise BusinessException(message="该邮箱尚未绑定账号，请确认后重试")
    if user.status != 1:
        raise BusinessException(message="账号已被封禁，无法重置密码，请联系管理员")

    record = (
        db.query(PasswordResetCode)
        .filter(PasswordResetCode.email == email, PasswordResetCode.used.is_(False))
        .order_by(PasswordResetCode.id.desc())
        .first()
    )
    if record is None:
        raise BusinessException(message="请先获取验证码")

    if datetime.now() > record.expires_at:
        raise BusinessException(message="验证码已过期，请重新获取")

    if record.attempts >= settings.RESET_CODE_MAX_ATTEMPTS:
        raise BusinessException(message="验证码错误次数过多，请重新获取")

    if not secrets.compare_digest(record.code_hash, _hash_code(code, email)):
        record.attempts += 1
        db.commit()
        left = settings.RESET_CODE_MAX_ATTEMPTS - record.attempts
        if left > 0:
            raise BusinessException(message=f"验证码错误，还可尝试 {left} 次")
        raise BusinessException(message="验证码错误次数过多，请重新获取")

    # 验证通过：更新密码并将验证码标记为已使用（一次性）
    user.password = hash_password(new_password)
    record.used = True
    db.commit()
