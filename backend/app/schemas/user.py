from datetime import datetime

from pydantic import BaseModel, ConfigDict


class UserLogin(BaseModel):
    username: str
    password: str


class UserResponse(BaseModel):
    id: int
    username: str
    name: str
    role: str
    email: str | None = None
    status: int
    avatar: str | None = None
    create_time: datetime | None = None
    model_config = ConfigDict(from_attributes=True)


class UserRegister(BaseModel):
    username: str
    password: str
    email: str | None = None
    name: str


class UserUpdate(BaseModel):
    name: str
    email: str | None = None
    avatar: str | None = None


class PasswordUpdata(BaseModel):
    """修改密码的请求参数"""

    old_password: str
    new_password: str


class ForgotCodeRequest(BaseModel):
    """发送密码找回验证码"""

    email: str


class ResetPasswordRequest(BaseModel):
    """通过邮箱验证码重置密码"""

    email: str
    code: str
    new_password: str


class UserCreate(BaseModel):
    username: str
    password: str = "12345"
    name: str
    role: str = "user"
    email: str | None = None
    status: int = 1
    avatar: str | None = None
