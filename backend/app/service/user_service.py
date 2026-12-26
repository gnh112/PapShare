from sqlalchemy import or_
from app.common.exception import BusinessException
from app.common.response import PageResponse
from app.models.user import User
from app.schemas.user import PasswordUpdata, UserResponse, UserUpdate
from sqlalchemy.orm import Session

from app.utils.password import hash_password, verify_password
from app.utils.email import validate_email_format, ensure_email_available


def get_user_info(user: User):
    return UserResponse.model_validate(user)


def update_user_info(db: Session, user: User, data: UserUpdate):
    user_dict = data.model_dump(exclude_none=True)
    if "email" in user_dict:
        # 空串归一化为 None（解绑邮箱），填写时校验格式与唯一性（排除自己）
        email = validate_email_format(user_dict["email"])
        ensure_email_available(db, email, exclude_user_id=user.id)
        user_dict["email"] = email
    for field, value in user_dict.items():
        setattr(user, field, value)
    db.commit()
    db.refresh(user)
    return UserResponse.model_validate(user)


def update_password(db: Session, user: User, data: PasswordUpdata):
    if not verify_password(data.old_password, user.password):
        raise BusinessException(message="原密码错误")
    if data.old_password == data.new_password:
        raise BusinessException(message="新密码不能和原密码相同")
    user.password = hash_password(data.new_password)
    db.commit()


def get_user_page_list(
    db: Session, page: int, page_size: int, keywords: str | None = None
):
    query = db.query(User)
    if keywords:
        query = query.filter(
            or_(User.username.like(f"%{keywords}%"), User.name.like(f"%{keywords}%"))
        )
    total = query.count()
    items = (
        query.order_by(User.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return PageResponse(
        list=[UserResponse.model_validate(item) for item in items], total=total
    )
