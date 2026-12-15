from fastapi import APIRouter, Depends
from app.schemas.user import UserLogin
from sqlalchemy.orm import Session
from app.database import get_db
from app.service import auth_service
from app.common.response import Response
from app.schemas.user import UserRegister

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
