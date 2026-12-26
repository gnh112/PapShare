"""管理员通用数据库管理接口（仅 admin）。"""

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.common.response import Response
from app.database import get_db
from app.dependencies.auth import get_current_admin
from app.models.user import User
from app.service import db_admin_service

router = APIRouter(
    prefix="/admin/db",
    tags=["管理员-数据库管理"],
    dependencies=[Depends(get_current_admin)],
)


class RowCreateRequest(BaseModel):
    values: dict


class RowUpdateRequest(BaseModel):
    pk: dict
    values: dict


class RowDeleteRequest(BaseModel):
    pk: dict


@router.get("/tables")
def list_tables():
    """获取所有数据表及其列结构。"""
    return Response.success(data=db_admin_service.list_tables())


@router.get("/{table}/rows")
def list_rows(
    table: str,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    keyword: str | None = None,
    db: Session = Depends(get_db),
):
    """分页查询指定表数据，可按关键词搜索字符串列。"""
    result = db_admin_service.list_rows(db, table, page, page_size, keyword)
    return Response.success(data=result)


@router.get("/{table}/options")
def table_options(table: str, db: Session = Depends(get_db)):
    """获取外键下拉选项。"""
    return Response.success(data=db_admin_service.table_options(db, table))


@router.post("/{table}/rows")
def create_row(table: str, data: RowCreateRequest, db: Session = Depends(get_db)):
    """新增一行记录。"""
    result = db_admin_service.create_row(db, table, data.values)
    return Response.success(message="新增成功", data=result)


@router.put("/{table}/rows")
def update_row(table: str, data: RowUpdateRequest, db: Session = Depends(get_db)):
    """按主键更新一行记录。"""
    result = db_admin_service.update_row(db, table, data.pk, data.values)
    return Response.success(message="保存成功", data=result)


@router.post("/{table}/rows/delete")
def delete_row(table: str, data: RowDeleteRequest, db: Session = Depends(get_db)):
    """按主键删除一行记录（POST 便于携带主键条件）。"""
    result = db_admin_service.delete_row(db, table, data.pk)
    return Response.success(message="删除成功", data=result)
