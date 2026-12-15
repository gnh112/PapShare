from app.common.exception import BusinessException
from app.schemas.user import UserLogin, UserRegister
from sqlalchemy.orm import Session
from app.models.user import User
from app.schemas.user import UserResponse
from app.utils.password import hash_password, verify_password
from app.utils.jwt import create_access_token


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
    user = db.query(User).filter(data.username == User.username).first()
    if user:
        raise BusinessException(message="账号已存在")
    user_model = User(
        username=data.username,
        password=hash_password(data.password),
        name=data.name,
        role="user",
        status=1,
        email=data.email,
    )
    db.add(user_model)
    db.commit()
    db.refresh(user_model)
