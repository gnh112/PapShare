"""邮箱格式校验、归一化与查重工具。

说明：
- 归一化：去除首尾空格并转小写，空串统一为 None（表示未绑定邮箱）。
- 格式校验：使用务实的正则覆盖常见邮箱形态，长度与 users.email 字段一致（50）。
- 唯一性：注册 / 修改资料时检查邮箱是否已被其他账号占用。
"""

import re

from sqlalchemy.orm import Session

from app.common.exception import BusinessException
from app.models.user import User

# 本地部分：字母数字开头结尾，中间允许 . _ % + -，且不允许连续的点
# 域名部分：标签以字母数字开头结尾，允许连字符，顶级域名为 2 个以上字母
_EMAIL_RE = re.compile(
    r"^[A-Za-z0-9](?:[A-Za-z0-9._%+\-]*[A-Za-z0-9])?"
    r"@[A-Za-z0-9](?:[A-Za-z0-9\-]*[A-Za-z0-9])?"
    r"(?:\.[A-Za-z0-9](?:[A-Za-z0-9\-]*[A-Za-z0-9])?)*"
    r"\.[A-Za-z]{2,}$"
)

MAX_EMAIL_LENGTH = 50


def normalize_email(email: str | None) -> str | None:
    """去除首尾空格、转小写；空值 / 空串归一化为 None。"""
    if email is None:
        return None
    email = str(email).strip().lower()
    return email or None


def is_valid_email(email: str | None) -> bool:
    """判断邮箱格式是否合法（调用前可先 normalize）。"""
    if not email or len(email) > MAX_EMAIL_LENGTH:
        return False
    if ".." in email.split("@", 1)[0]:
        return False
    return bool(_EMAIL_RE.match(email))


def validate_email_format(email: str | None) -> str | None:
    """归一化并校验邮箱格式。

    - 空值返回 None（邮箱为可选项时表示不填写 / 解绑）；
    - 格式不合法抛出 BusinessException，由全局处理器返回明确提示。
    """
    normalized = normalize_email(email)
    if normalized is not None and not is_valid_email(normalized):
        raise BusinessException(message="邮箱格式不正确，请输入有效的邮箱地址")
    return normalized


def get_user_by_email(db: Session, email: str | None) -> User | None:
    """按邮箱查询用户（邮箱已归一化；MySQL 默认排序规则本身大小写不敏感）。"""
    email = normalize_email(email)
    if email is None:
        return None
    return db.query(User).filter(User.email == email).first()


def ensure_email_available(
    db: Session, email: str | None, exclude_user_id: int | None = None
) -> None:
    """校验邮箱未被其他账号占用；exclude_user_id 用于修改资料时排除自己。"""
    email = normalize_email(email)
    if email is None:
        return
    query = db.query(User).filter(User.email == email)
    if exclude_user_id is not None:
        query = query.filter(User.id != exclude_user_id)
    if query.first():
        raise BusinessException(message="该邮箱已被其他账号绑定，请更换邮箱")
