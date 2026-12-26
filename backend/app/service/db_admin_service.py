"""管理员通用数据管理服务。

通过 SQLAlchemy Core 按“表名 / 列名白名单”操作 Base.metadata 中已注册的表，
不拼接、不执行前端传入的 SQL，避免 SQL 注入。支持：
- 枚举所有表与列结构（主键、可空、注释、外键、控件类型）
- 分页查询 + 字符串列关键词搜索
- 新增 / 更新 / 删除（按主键定位，自动类型转换与完整性错误提示）
- users.password 脱敏返回，编辑留空不改、填写明文自动 bcrypt 加密
"""

from datetime import datetime, date
from decimal import Decimal

from sqlalchemy import (
    String,
    Text,
    Integer,
    Float,
    Numeric,
    Boolean,
    DateTime,
    Date,
    JSON,
    select,
    insert,
    update,
    delete,
    func,
    or_,
)
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.common.exception import BusinessException
from app.database import Base
from app.utils.password import hash_password

# 密码类列：列表不回显哈希，编辑时留空表示不修改
PASSWORD_COLUMNS = {"password"}
PASSWORD_MASK = "******"

# 外键下拉时用于展示的文本列优先级
_LABEL_CANDIDATES = ["name", "title", "username", "filename", "url", "content"]


# --------------------------------------------------------------------------- #
# 元数据
# --------------------------------------------------------------------------- #
def _get_table(table_name: str):
    table = Base.metadata.tables.get(table_name)
    if table is None:
        raise BusinessException(message=f"数据表 {table_name} 不存在", code=404)
    return table


def _control_type(column) -> str:
    """把数据库列类型映射为前端控件类型。"""
    col_type = column.type
    # 注意判断顺序：Text 是 String 子类，Boolean 需在数值类型前
    if isinstance(col_type, Boolean):
        return "boolean"
    if isinstance(col_type, DateTime):
        return "datetime"
    if isinstance(col_type, Date):
        return "date"
    if isinstance(col_type, Text):
        return "textarea"
    if isinstance(col_type, JSON):
        return "json"
    if isinstance(col_type, Integer):
        return "integer"
    if isinstance(col_type, (Float, Numeric)):
        return "float"
    if isinstance(col_type, String):
        return "string"
    return "other"


def _default_value(column):
    """仅返回标量默认值；函数默认值（如 datetime.now）无法静态展示，返回 None。"""
    if column.default is not None:
        arg = getattr(column.default, "arg", None)
        if isinstance(arg, (str, int, float, bool)):
            return arg
    return None


def _column_meta(column) -> dict:
    fk = None
    if column.foreign_keys:
        fk_obj = next(iter(column.foreign_keys))
        fk = {
            "ref_table": fk_obj.column.table.name,
            "ref_column": fk_obj.column.name,
        }
    return {
        "name": column.name,
        "label": column.comment or column.name,
        "type": _control_type(column),
        "db_type": str(column.type),
        "nullable": column.nullable,
        "pk": column.primary_key,
        "autoincrement": bool(column.autoincrement),
        "default": _default_value(column),
        "has_default": _has_db_default(column),
        "comment": column.comment or "",
        "fk": fk,
        "password": column.name in PASSWORD_COLUMNS,
    }


def list_tables() -> list[dict]:
    result = []
    for table in Base.metadata.tables.values():
        pk_names = [c.name for c in table.primary_key.columns]
        result.append(
            {
                "name": table.name,
                "comment": table.comment or "",
                "primary_keys": pk_names,
                "columns": [_column_meta(c) for c in table.columns],
            }
        )
    result.sort(key=lambda x: x["name"])
    return result


# --------------------------------------------------------------------------- #
# 查询
# --------------------------------------------------------------------------- #
def _serialize(value):
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d %H:%M:%S")
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, (bytes, bytearray)):
        return None
    return value


def list_rows(
    db: Session,
    table_name: str,
    page: int = 1,
    page_size: int = 20,
    keyword: str | None = None,
):
    table = _get_table(table_name)
    page = max(1, page)
    page_size = min(100, max(1, page_size))

    query = select(table)
    count_query = select(func.count()).select_from(table)

    keyword = (keyword or "").strip()
    if keyword:
        string_columns = [
            c for c in table.columns if isinstance(c.type, (String, Text))
        ]
        if string_columns:
            conditions = [
                c.cast(String).like(f"%{keyword}%") for c in string_columns
            ]
            condition = or_(*conditions)
            query = query.where(condition)
            count_query = count_query.where(condition)

    total = db.execute(count_query).scalar_one()

    pk_columns = list(table.primary_key.columns)
    if pk_columns:
        query = query.order_by(pk_columns[0].desc())

    query = query.offset((page - 1) * page_size).limit(page_size)
    rows = db.execute(query).mappings().all()

    items = []
    for row in rows:
        item = {}
        for key, value in dict(row).items():
            if key in PASSWORD_COLUMNS and value:
                item[key] = PASSWORD_MASK
            else:
                item[key] = _serialize(value)
        items.append(item)

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "primary_keys": [c.name for c in pk_columns],
        "items": items,
    }


def table_options(db: Session, table_name: str, limit: int = 200):
    """供外键下拉使用：返回主键值 + 自动挑选的文本标签。"""
    table = _get_table(table_name)
    pk_columns = list(table.primary_key.columns)
    if not pk_columns:
        return []

    label_name = next(
        (n for n in _LABEL_CANDIDATES if n in table.columns),
        None,
    )
    pk_col = pk_columns[0]
    select_cols = [pk_col]
    label_col = None
    if label_name and label_name != pk_col.name:
        label_col = table.columns[label_name]
        select_cols.append(label_col)

    rows = db.execute(select(*select_cols).limit(limit)).all()
    options = []
    for row in rows:
        value = row[0]
        if label_col is not None and row[1] is not None:
            label = str(row[1])
            if len(label) > 30:
                label = label[:30] + "…"
        else:
            label = str(value)
        options.append({"value": value, "label": f"{label}（#{value}）"})
    return options


# --------------------------------------------------------------------------- #
# 类型转换
# --------------------------------------------------------------------------- #
def _parse_datetime(value: str) -> datetime:
    text = value.strip().replace("T", " ")
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            continue
    raise BusinessException(message=f"日期时间格式不正确：{value}")


def _coerce_value(column, value, *, is_update: bool):
    """把前端提交的值转换为数据库驱动可接受的 Python 值。"""
    col_type = column.type

    # 空值处理
    if value is None or (isinstance(value, str) and value.strip() == ""):
        if column.nullable:
            return None
        # NOT NULL 的字符串列允许空串（如描述类字段）
        if isinstance(col_type, String):
            return ""
        return None

    if isinstance(col_type, Boolean):
        if isinstance(value, bool):
            return value
        return str(value).strip().lower() in ("1", "true", "yes", "on", "是")

    if isinstance(col_type, DateTime):
        if isinstance(value, datetime):
            return value
        return _parse_datetime(str(value))

    if isinstance(col_type, Date):
        if isinstance(value, date) and not isinstance(value, datetime):
            return value
        if isinstance(value, datetime):
            return value.date()
        return date.fromisoformat(str(value).strip()[:10])

    if isinstance(col_type, Integer):
        try:
            return int(float(value))
        except (TypeError, ValueError):
            raise BusinessException(message=f"字段「{column.comment or column.name}」需要整数")

    if isinstance(col_type, (Float, Numeric)):
        try:
            return float(value)
        except (TypeError, ValueError):
            raise BusinessException(message=f"字段「{column.comment or column.name}」需要数字")

    if isinstance(col_type, JSON):
        if isinstance(value, (dict, list)):
            return value
        import json

        try:
            return json.loads(value)
        except (TypeError, ValueError):
            raise BusinessException(message=f"字段「{column.comment or column.name}」需要合法 JSON")

    return str(value)


def _has_db_default(column) -> bool:
    return column.default is not None or column.server_default is not None


def _pk_conditions(table, pk: dict):
    pk_names = [c.name for c in table.primary_key.columns]
    if not pk or not all(name in pk for name in pk_names):
        raise BusinessException(message="缺少主键条件，无法定位记录")
    return [table.columns[name] == pk[name] for name in pk_names]


def _integrity_message(exc: IntegrityError) -> str:
    raw = str(getattr(exc, "orig", exc))
    low = raw.lower()
    if "duplicate entry" in low or "unique constraint" in low:
        return "违反唯一约束：存在重复的唯一字段（如用户名、邮箱、标签名等）"
    if "foreign key constraint" in low or "foreign key" in low:
        return "外键约束失败：关联记录不存在，或该记录仍被其他数据引用"
    if "cannot be null" in low or "not null constraint" in low:
        return "存在必填字段未填写"
    return f"数据完整性校验失败：{raw[:200]}"


# --------------------------------------------------------------------------- #
# 增 / 改 / 删
# --------------------------------------------------------------------------- #
def create_row(db: Session, table_name: str, values: dict):
    table = _get_table(table_name)
    if not isinstance(values, dict):
        raise BusinessException(message="提交数据格式不正确")

    data = {}
    for column in table.columns:
        if column.name not in values:
            continue

        raw = values[column.name]

        # 自增主键留空时省略，由数据库生成
        if (
            column.primary_key
            and column.autoincrement
            and (raw is None or raw == "")
        ):
            continue

        if column.name in PASSWORD_COLUMNS:
            if raw is None or raw == "" or raw == PASSWORD_MASK:
                if _has_db_default(column) or column.nullable:
                    value = None
                else:
                    raise BusinessException(message="新增用户时密码不能为空")
            else:
                value = hash_password(str(raw))
        else:
            value = _coerce_value(column, raw, is_update=False)

        # 空值且列有默认值 / 自增时省略，让默认值生效
        if value is None and (_has_db_default(column) or column.primary_key):
            continue
        data[column.name] = value

    try:
        result = db.execute(insert(table).values(**data))
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise BusinessException(message=_integrity_message(exc))
    except Exception as exc:
        db.rollback()
        raise BusinessException(message=f"新增失败：{str(exc)[:200]}")

    pk_names = [c.name for c in table.primary_key.columns]
    inserted_pk = {}
    if pk_names and result.inserted_primary_key:
        for name, val in zip(pk_names, result.inserted_primary_key):
            inserted_pk[name] = _serialize(val)
    return {"pk": inserted_pk}


def update_row(db: Session, table_name: str, pk: dict, values: dict):
    table = _get_table(table_name)
    if not isinstance(values, dict):
        raise BusinessException(message="提交数据格式不正确")

    conditions = _pk_conditions(table, pk)
    pk_names = set(table.primary_key.columns.keys())

    data = {}
    for column in table.columns:
        name = column.name
        if name in pk_names or name not in values:
            continue

        raw = values[name]

        if name in PASSWORD_COLUMNS:
            # 掩码或留空：不修改密码
            if raw is None or raw == "" or raw == PASSWORD_MASK:
                continue
            data[name] = hash_password(str(raw))
        else:
            data[name] = _coerce_value(column, raw, is_update=True)

    # 通用更新时自动刷新 update_time（若存在该列）
    if "update_time" in table.columns and "update_time" not in data:
        data["update_time"] = datetime.now()

    if not data:
        raise BusinessException(message="没有需要更新的字段（主键与未变更的密码不会被修改）")

    try:
        result = db.execute(
            update(table).where(*conditions).values(**data)
        )
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise BusinessException(message=_integrity_message(exc))
    except Exception as exc:
        db.rollback()
        raise BusinessException(message=f"更新失败：{str(exc)[:200]}")

    if result.rowcount == 0:
        raise BusinessException(message="记录不存在或已被删除", code=404)
    return {"updated": result.rowcount}


def delete_row(db: Session, table_name: str, pk: dict):
    table = _get_table(table_name)
    conditions = _pk_conditions(table, pk)

    try:
        result = db.execute(delete(table).where(*conditions))
        db.commit()
    except IntegrityError:
        db.rollback()
        raise BusinessException(
            message="该记录被其他表通过外键引用，无法删除。请先删除或解除关联数据后再试。"
        )
    except Exception as exc:
        db.rollback()
        raise BusinessException(message=f"删除失败：{str(exc)[:200]}")

    if result.rowcount == 0:
        raise BusinessException(message="记录不存在或已被删除", code=404)
    return {"deleted": result.rowcount}
