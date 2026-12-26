import logging

import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from app.common.exception import BusinessException
from app.database import get_db
from app.utils.jwt import decode_access_token
from app.models.user import User

logger = logging.getLogger("auth")

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


def get_current_user(
    token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)
):
    """jwt token 鉴权验证"""
    try:
        payload = decode_access_token(token)
    except jwt.ExpiredSignatureError:
        logger.info("鉴权失败：token 已过期")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="登录已过期，请重新登录",
        )
    except Exception:
        logger.info("鉴权失败：token 无效或签名校验失败")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="登录状态无效，请重新登录",
        )
    # 获取到用户ID
    user_id = payload.get("user_id")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="无效的登录凭证"
        )
    # 根据user_id查寻用户
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        # 常见于重置/切换数据库后，旧 token 中的用户在新库不存在
        logger.warning("鉴权失败：token 对应用户不存在，user_id=%s", user_id)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="登录账号不存在或登录状态已失效，请重新登录",
        )
    if user.status != 1:
        logger.info("鉴权失败：账号被封禁，user_id=%s", user_id)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="账号已被封禁"
        )
    return user


def get_current_admin(current_user: User = Depends(get_current_user)):
    """判断JWT token内角色是否为admin"""
    if current_user.role != "admin":
        raise BusinessException(message="无权限访问", code=403)
    return current_user


def get_current_user_optional(
    request: Request, db: Session = Depends(get_db)
):
    """可选登录鉴权。

    用于首页推荐这类“未登录访客也能看、登录后按身份个性化”的公开接口：
    没有 token、token 过期/无效、用户不存在或被封禁时一律返回 None，
    不抛 401，避免访客浏览首页被打断。
    """
    authorization = request.headers.get("Authorization", "")
    if not authorization.lower().startswith("bearer "):
        return None

    token = authorization.split(" ", 1)[1].strip()
    if not token:
        return None

    try:
        payload = decode_access_token(token)
    except Exception:
        return None

    user_id = payload.get("user_id")
    if not user_id:
        return None

    user = db.query(User).filter(User.id == user_id).first()
    if not user or user.status != 1:
        return None

    return user
