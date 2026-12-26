"""邮箱归一化与格式校验单元测试。"""
import pytest

from app.common.exception import BusinessException
from app.utils.email import (
    is_valid_email,
    normalize_email,
    validate_email_format,
)


class TestNormalize:
    def test_strip_and_lower(self):
        assert normalize_email("  Foo@Bar.COM ") == "foo@bar.com"

    @pytest.mark.parametrize("value", ["", "   ", None])
    def test_blank_to_none(self, value):
        assert normalize_email(value) is None


class TestFormat:
    @pytest.mark.parametrize(
        "email",
        [
            "alice@example.com",
            "a.b+tag@sub.example.co.uk",
            "user_01@test.cn",
            "x-y@a-b.example.org",
        ],
    )
    def test_valid_emails(self, email):
        assert is_valid_email(normalize_email(email)) is True

    @pytest.mark.parametrize(
        "email",
        [
            "abc",  # 没有 @
            "abc@",  # 缺少域名
            "abc@example",  # 域名缺少顶级域
            "abc@.com",  # 域名以点开头
            "abc@example..com",  # 域名连续点
            "ab..cd@example.com",  # 本地部分连续点
            "a@b.c",  # 顶级域只有 1 个字母
            "@example.com",  # 缺少本地部分
            "a b@example.com",  # 含空格
        ],
    )
    def test_invalid_emails(self, email):
        assert is_valid_email(email) is False

    def test_too_long(self):
        # 总长超过 users.email 的 50 字符限制
        email = ("a" * 45) + "@x.com"
        assert len(email) > 50
        assert is_valid_email(email) is False


class TestValidateOrRaise:
    def test_none_means_optional(self):
        assert validate_email_format(None) is None
        assert validate_email_format("   ") is None

    def test_invalid_raises_business_exception(self):
        with pytest.raises(BusinessException) as exc:
            validate_email_format("not-an-email")
        assert "邮箱格式" in exc.value.message

    def test_returns_normalized(self):
        assert validate_email_format("  Bob@Example.COM ") == "bob@example.com"
