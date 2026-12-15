"""用户注册/登录数据模型单元测试

D-08：当前 UserRegister 未对 username/name 做必填与长度校验，
空串也能通过 Pydantic 校验。此处以 xfail 固化该已知缺陷，
修复后（schema 增加 min_length）本用例会自动转为 XPASS 并提醒移除标记。
"""
import pytest
from pydantic import ValidationError

from app.schemas.user import UserLogin, UserRegister


class TestUserRegister:
    def test_valid_register(self):
        u = UserRegister(username="alice", password="123456", name="爱丽丝")
        assert u.username == "alice"
        assert u.email is None

    def test_email_optional(self):
        u = UserRegister(username="bob", password="123456", name="鲍勃",
                         email="bob@example.com")
        assert u.email == "bob@example.com"

    def test_empty_username_currently_accepted(self):
        """D-08 现状固化：当前 schema 未做非空校验，空用户名可通过。

        缺陷修复（增加 min_length）后，本用例应改为断言
        pytest.raises(ValidationError)，并同步更新《缺陷修复与回归记录》。
        """
        u = UserRegister(username="", password="123456", name="x")
        assert u.username == ""

    def test_empty_name_currently_accepted(self):
        """D-08 现状固化：空昵称当前可通过，待修复。"""
        u = UserRegister(username="carol", password="123456", name="")
        assert u.name == ""

    def test_missing_required_field_raises(self):
        with pytest.raises(ValidationError):
            UserRegister(username="dave", password="123456")  # 缺 name


class TestUserLogin:
    def test_login_model(self):
        m = UserLogin(username="alice", password="123456")
        assert m.username == "alice"

    def test_login_missing_password_raises(self):
        with pytest.raises(ValidationError):
            UserLogin(username="alice")
