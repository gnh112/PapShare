"""密码找回（邮箱验证码）业务流程测试。

使用 SQLite 内存库，不依赖本地 MySQL；SMTP 保持未配置状态，
通过 RESET_CODE_ECHO 让发送接口返回验证码，模拟“收邮件”。
"""
from datetime import datetime, timedelta

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.common.exception import BusinessException
from app.config import settings
from app.database import Base
from app.models.user import User
from app.models.password_reset import PasswordResetCode
from app.schemas.user import UserRegister
from app.service import auth_service
from app.utils.password import hash_password, verify_password


@pytest.fixture
def db(monkeypatch):
    # 测试期间关闭重发间隔与错误次数限制的时间干扰，单独用例再按需打开
    monkeypatch.setattr(settings, "RESET_CODE_RESEND_SECONDS", 0)
    monkeypatch.setattr(settings, "RESET_CODE_ECHO", True)
    monkeypatch.setattr(settings, "SMTP_HOST", "")
    monkeypatch.setattr(settings, "SMTP_USER", "")
    monkeypatch.setattr(settings, "SMTP_PASSWORD", "")

    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False)
    session = TestingSession()

    user = User(
        username="alice",
        password=hash_password("oldpass123"),
        name="爱丽丝",
        role="user",
        status=1,
        email="alice@example.com",
    )
    session.add(user)
    session.commit()
    yield session
    session.close()


def _latest_code_record(db):
    return (
        db.query(PasswordResetCode)
        .order_by(PasswordResetCode.id.desc())
        .first()
    )


class TestSendCode:
    def test_invalid_email(self, db):
        with pytest.raises(BusinessException, match="邮箱格式"):
            auth_service.send_reset_code(db, "abc@")

    def test_unregistered_email(self, db):
        with pytest.raises(BusinessException, match="尚未绑定"):
            auth_service.send_reset_code(db, "nobody@example.com")

    def test_banned_user(self, db):
        user = db.query(User).filter_by(username="alice").first()
        user.status = 0
        db.commit()
        with pytest.raises(BusinessException, match="封禁"):
            auth_service.send_reset_code(db, "alice@example.com")

    def test_send_success_echo_code(self, db):
        result = auth_service.send_reset_code(db, "  Alice@Example.com ")
        assert result["dev_mode"] is True
        assert result["sent"] is False
        assert len(result["dev_code"]) == 6
        record = _latest_code_record(db)
        assert record.email == "alice@example.com"
        assert record.used is False
        # 数据库不存明文验证码
        assert result["dev_code"] not in (record.code_hash or "")

    def test_resend_rate_limit(self, db, monkeypatch):
        monkeypatch.setattr(settings, "RESET_CODE_RESEND_SECONDS", 60)
        auth_service.send_reset_code(db, "alice@example.com")
        with pytest.raises(BusinessException, match="频繁"):
            auth_service.send_reset_code(db, "alice@example.com")


class TestResetPassword:
    def test_wrong_code_increments_attempts(self, db):
        auth_service.send_reset_code(db, "alice@example.com")
        with pytest.raises(BusinessException, match="验证码错误"):
            auth_service.reset_password(
                db, "alice@example.com", "000000", "newpass123"
            )
        record = _latest_code_record(db)
        assert record.attempts == 1

    def test_new_password_too_short(self, db):
        auth_service.send_reset_code(db, "alice@example.com")
        with pytest.raises(BusinessException, match="至少 6 位"):
            auth_service.reset_password(
                db, "alice@example.com", "123456", "123"
            )

    def test_expired_code(self, db):
        result = auth_service.send_reset_code(db, "alice@example.com")
        record = _latest_code_record(db)
        record.expires_at = datetime.now() - timedelta(minutes=1)
        db.commit()
        with pytest.raises(BusinessException, match="过期"):
            auth_service.reset_password(
                db, "alice@example.com", result["dev_code"], "newpass123"
            )

    def test_reset_success_and_code_one_time(self, db):
        result = auth_service.send_reset_code(db, "alice@example.com")
        code = result["dev_code"]

        auth_service.reset_password(
            db, "alice@example.com", code, "newpass456"
        )

        user = db.query(User).filter_by(username="alice").first()
        assert verify_password("newpass456", user.password) is True
        assert verify_password("oldpass123", user.password) is False

        # 验证码一次性：同一 code 不能再次使用
        with pytest.raises(BusinessException, match="请先获取验证码"):
            auth_service.reset_password(
                db, "alice@example.com", code, "another789"
            )

    def test_too_many_wrong_attempts(self, db, monkeypatch):
        monkeypatch.setattr(settings, "RESET_CODE_MAX_ATTEMPTS", 2)
        result = auth_service.send_reset_code(db, "alice@example.com")
        valid_code = result["dev_code"]

        # 连续输错 2 次
        for _ in range(2):
            with pytest.raises(BusinessException):
                auth_service.reset_password(
                    db, "alice@example.com", "000000", "newpass123"
                )

        # 达到上限后，即使第 3 次输入的是正确验证码也拒绝，要求重新获取
        with pytest.raises(BusinessException, match="错误次数过多"):
            auth_service.reset_password(
                db, "alice@example.com", valid_code, "newpass123"
            )


class TestRegisterEmail:
    def test_duplicate_email_rejected(self, db):
        data = UserRegister(
            username="bob", password="123456", name="鲍勃",
            email="alice@example.com",
        )
        with pytest.raises(BusinessException, match="已被其他账号"):
            auth_service.register(data, db)

    def test_invalid_email_rejected(self, db):
        data = UserRegister(
            username="carol", password="123456", name="卡罗尔", email="bad-email"
        )
        with pytest.raises(BusinessException, match="邮箱格式"):
            auth_service.register(data, db)

    def test_email_normalized_before_save(self, db):
        data = UserRegister(
            username="dave", password="123456", name="戴夫",
            email="  Dave@Example.COM ",
        )
        auth_service.register(data, db)
        user = db.query(User).filter_by(username="dave").first()
        assert user.email == "dave@example.com"

    def test_optional_email_still_allowed(self, db):
        data = UserRegister(username="erin", password="123456", name="艾琳")
        auth_service.register(data, db)
        user = db.query(User).filter_by(username="erin").first()
        assert user.email is None
