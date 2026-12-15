"""密码哈希工具单元测试（白盒：覆盖 hash/verify 两个分支）"""
import pytest

from app.utils.password import hash_password, verify_password


class TestPassword:
    def test_hash_returns_bcrypt_string(self):
        h = hash_password("Papper@2026")
        assert isinstance(h, str)
        assert h.startswith("$2b$")
        assert len(h) == 60

    def test_verify_correct_password(self):
        h = hash_password("secret123")
        assert verify_password("secret123", h) is True

    def test_verify_wrong_password(self):
        h = hash_password("secret123")
        assert verify_password("wrong-pass", h) is False

    def test_salt_is_random(self):
        """同一明文两次哈希结果不同（bcrypt 随机盐）"""
        assert hash_password("same") != hash_password("same")

    def test_empty_password_allowed_by_hash(self):
        """当前实现允许空串哈希（业务层应另行校验，见 D-08）"""
        h = hash_password("")
        assert verify_password("", h) is True
