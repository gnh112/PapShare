from fastapi import APIRouter, Depends
from app.common.response import Response
from app.database import get_db
from app.models.user import User
from app.dependencies.auth import get_current_admin, get_current_user
from app.schemas.user import PasswordUpdata, UserResponse, UserUpdate
from app.service import user_service
from sqlalchemy.orm import Session
from app.models.wallpaper import Wallpaper, BrowseHistory, DownloadHistory
from app.schemas.wallpaper import WallpaperResponse

router = APIRouter(prefix="/user", tags=["用户信息"])


@router.get("/me")
def get_user_info(current_user: User = Depends(get_current_user)):
    """获取当前登录用户信息"""
    return Response.success(data=user_service.get_user_info(current_user))


@router.put("/me")
def update_user_info(
    data: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """更新当前用户信息的接口"""
    res = user_service.update_user_info(db, current_user, data)
    return Response.success(data=res)


@router.put("/password")
def update_password(
    data: PasswordUpdata,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user_service.update_password(db, current_user, data)
    return Response.success()


@router.get("/userpage")
def get_user_page_list(
    page: int = 1,
    page_size: int = 10,
    keywords: str | None = None,
    current_user: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    res = user_service.get_user_page_list(db, page, page_size, keywords)
    return Response.success(data=res)


@router.get("/history/browse")
def get_browse_history(
    page: int = 1,
    page_size: int = 20,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # 联表查询用户浏览记录，并按时间倒序
    query = (
        db.query(Wallpaper)
        .join(BrowseHistory, BrowseHistory.wallpaper_id == Wallpaper.id)
        .filter(BrowseHistory.user_id == current_user.id)
        .order_by(BrowseHistory.id.desc())
    )

    total = query.count()
    items = query.offset((page - 1) * page_size).limit(page_size).all()

    result = []
    for wp in items:
        wp_data = WallpaperResponse.model_validate(wp).model_dump()
        wp_data["tags"] = [t.name for t in wp.tags]
        result.append(wp_data)
    return Response.success(data={"items": result, "total": total})


@router.get("/history/download")
def get_download_history(
    page: int = 1,
    page_size: int = 20,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = (
        db.query(Wallpaper)
        .join(DownloadHistory, DownloadHistory.wallpaper_id == Wallpaper.id)
        .filter(DownloadHistory.user_id == current_user.id)
        .order_by(DownloadHistory.id.desc())
    )

    total = query.count()
    items = query.offset((page - 1) * page_size).limit(page_size).all()

    result = []
    for wp in items:
        wp_data = WallpaperResponse.model_validate(wp).model_dump()
        wp_data["tags"] = [t.name for t in wp.tags]
        result.append(wp_data)
    return Response.success(data={"items": result, "total": total})


@router.delete("/history/browse/{wallpaper_id}")
def delete_browse_history(
    wallpaper_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # 删除该用户对该图片的浏览记录
    db.query(BrowseHistory).filter(
        BrowseHistory.user_id == current_user.id,
        BrowseHistory.wallpaper_id == wallpaper_id,
    ).delete()
    db.commit()
    return Response.success(message="已删除该记录")


@router.delete("/history/browse")
def clear_browse_history(
    db: Session = Depends(get_db), current_user: User = Depends(get_current_user)
):
    # 清空该用户的所有浏览记录
    db.query(BrowseHistory).filter(BrowseHistory.user_id == current_user.id).delete()
    db.commit()
    return Response.success(message="已清空浏览记录")


@router.delete("/history/download/{wallpaper_id}")
def delete_download_history(
    wallpaper_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    db.query(DownloadHistory).filter(
        DownloadHistory.user_id == current_user.id,
        DownloadHistory.wallpaper_id == wallpaper_id,
    ).delete()
    db.commit()
    return Response.success(message="已删除该记录")


@router.delete("/history/download")
def clear_download_history(
    db: Session = Depends(get_db), current_user: User = Depends(get_current_user)
):
    db.query(DownloadHistory).filter(
        DownloadHistory.user_id == current_user.id
    ).delete()
    db.commit()
    return Response.success(message="已清空下载记录")
