from fastapi import APIRouter, Depends, Request
from app.schemas.user import (
    UserLogin,
    UserRegister,
    ForgotCodeRequest,
    ResetPasswordRequest,
)
from sqlalchemy.orm import Session
from app.database import get_db
from app.service import auth_service
from app.common.response import Response

router = APIRouter(prefix="/auth", tags=["权限验证"])


@router.post("/login")
def login(data: UserLogin, db: Session = Depends(get_db)):
    result = auth_service.login(data, db)
    # 返回信息
    return Response.success(
        message="登录成功",
        data=result,
    )


@router.post("/register")
def register(data: UserRegister, db: Session = Depends(get_db)):
    auth_service.register(data, db)
    # 返回信息
    return Response.success(
        message="注册成功",
    )


@router.post("/password/forgot-code")
def forgot_password_code(
    data: ForgotCodeRequest, request: Request, db: Session = Depends(get_db)
):
    """密码找回第一步：向已绑定的邮箱发送验证码。"""
    client_ip = request.client.host if request.client else None
    result = auth_service.send_reset_code(db, data.email, client_ip)
    return Response.success(
        message="验证码已发送，请注意查收（10 分钟内有效）",
        data=result,
    )


@router.post("/password/reset")
def reset_password(data: ResetPasswordRequest, db: Session = Depends(get_db)):
    """密码找回第二步：校验验证码并设置新密码。"""
    auth_service.reset_password(db, data.email, data.code, data.new_password)
    return Response.success(message="密码重置成功，请使用新密码登录")
