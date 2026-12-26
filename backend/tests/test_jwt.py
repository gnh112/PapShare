"""JWT 令牌工具单元测试（白盒：签发、解析、过期、篡改四类分支）"""
import datetime as dt

import jwt
import pytest

from app.config import settings
from app.utils.jwt import create_access_token, decode_access_token


class TestJWT:
    def test_create_and_decode(self):
        token = create_access_token(42)
        payload = decode_access_token(token)
        assert payload["user_id"] == 42
        assert "exp" in payload

    def test_expiry_hours_configured(self):
        assert settings.JWT_EXPIRE_HOURS > 0

    def test_expired_token_raises(self):
        # PyJWT 按 UTC 校验 exp，须使用带时区的 UTC 时间构造过期令牌
        past = dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=1)
        token = jwt.encode(
            {"user_id": 1, "exp": past},
            settings.JWT_SECRET_KEY,
            algorithm=settings.JWT_ALGORITHM,
        )
        with pytest.raises(jwt.ExpiredSignatureError):
            decode_access_token(token)

    def test_tampered_token_raises(self):
        token = create_access_token(1)
        # 篡改签名中段的一个字符（避开末尾 base64 填充位，保证签名必然变化）
        head, payload, sig = token.split(".")
        idx = len(sig) // 2
        replacement = "A" if sig[idx] != "A" else "B"
        tampered_sig = sig[:idx] + replacement + sig[idx + 1 :]
        with pytest.raises(jwt.InvalidSignatureError):
            decode_access_token(f"{head}.{payload}.{tampered_sig}")

    def test_wrong_secret_raises(self):
        token = jwt.encode(
            {"user_id": 1, "exp": dt.datetime.now() + dt.timedelta(hours=1)},
            "another-secret",
            algorithm=settings.JWT_ALGORITHM,
        )
        with pytest.raises(jwt.InvalidSignatureError):
            decode_access_token(token)
