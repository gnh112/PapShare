# app/api/wallpapers.py
from sqlalchemy import or_
import os, time, uuid, shutil
from pathlib import Path
from fastapi import APIRouter, Depends, UploadFile, File, Form, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.wallpaper import (
    BrowseHistory,
    Comment,
    DownloadHistory,
    Favorite,
    Wallpaper,
    Tag,
    wallpaper_tags,
)
from app.models.user import User
from app.dependencies.auth import (
    get_current_admin,
    get_current_user,
    get_current_user_optional,
)
from app.service.recommend_service import recommend_wallpapers
from app.schemas.wallpaper import CommentCreate, CommentResponse, WallpaperResponse
from app.common.response import Response
from app.common.exception import BusinessException
from app.config import ALLOWED_EXTENSIONS, MAX_FILE_SIZE, UPLOAD_DIR
from app.utils.image import make_thumbnail
from app.models.wallpaper import Like, Favorite
from sqlalchemy import func

router = APIRouter(prefix="/wallpapers", tags=["壁纸模块"])


# 1. 获取壁纸列表（带分页、搜索、排序）
@router.get("")
def get_wallpapers(
    page: int = 1,
    page_size: int = 10,
    keyword: str | None = None,
    sort: str = "latest",  # latest / hot / likes / favorites / downloads / views
    db: Session = Depends(get_db),
):
    query = db.query(Wallpaper).filter(Wallpaper.status == "approved")

    # ★ 核心修改点 1：多字段模糊搜索
    if keyword:
        search_pattern = f"%{keyword}%"
        query = query.filter(
            or_(
                Wallpaper.title.like(search_pattern),
                Wallpaper.description.like(search_pattern),
                Wallpaper.tags.any(Tag.name.like(search_pattern)),  # 搜标签
                Wallpaper.author.has(User.name.like(search_pattern)),  # 搜作者昵称
                Wallpaper.author.has(User.username.like(search_pattern)),  # 搜作者账号
            )
        )

    sort = (sort or "latest").lower()

    if sort in ("hot", "popular"):
        # 热度加权：点赞3 + 收藏4 + 下载2 + 浏览1，同分时新的在前
        heat = (
            Wallpaper.like_count * 3
            + Wallpaper.favorite_count * 4
            + Wallpaper.download_count * 2
            + Wallpaper.view_count * 1
        )
        query = query.order_by(heat.desc(), Wallpaper.create_time.desc())
    elif sort in ("likes", "like"):
        query = query.order_by(
            Wallpaper.like_count.desc(), Wallpaper.create_time.desc()
        )
    elif sort in ("favorites", "favorite", "collects"):
        query = query.order_by(
            Wallpaper.favorite_count.desc(), Wallpaper.create_time.desc()
        )
    elif sort in ("downloads", "download"):
        query = query.order_by(
            Wallpaper.download_count.desc(), Wallpaper.create_time.desc()
        )
    elif sort in ("views", "view"):
        query = query.order_by(
            Wallpaper.view_count.desc(), Wallpaper.create_time.desc()
        )
    else:
        # latest / newest / 未识别的值 → 按上传时间倒序
        query = query.order_by(Wallpaper.create_time.desc())

    total = query.count()
    items = query.offset((page - 1) * page_size).limit(page_size).all()

    # ★ 核心修改点 2：处理数据返回格式
    result = []
    for wp in items:
        wp_data = WallpaperResponse.model_validate(wp).model_dump()

        # 把标签对象转成字符串数组
        wp_data["tags"] = [t.name for t in wp.tags]

        # 把作者信息带上
        wp_data["author"] = (
            {"id": wp.author.id, "username": wp.author.username, "name": wp.author.name, "avatar": wp.author.avatar}
            if wp.author
            else None
        )

        result.append(wp_data)

    return Response.success(data={"items": result, "total": total})


# 获取我上传的壁纸（必须放在 /{wallpaper_id} 前面！）
@router.get("/mine")
def get_my_wallpapers(
    page: int = 1,
    page_size: int = 10,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),  # 必须登录才能看
):
    query = db.query(Wallpaper).filter(Wallpaper.user_id == current_user.id)

    total = query.count()
    # 按时间倒序，最新的在最前面
    items = (
        query.order_by(Wallpaper.create_time.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    result = []
    for wp in items:
        wp_data = WallpaperResponse.model_validate(wp).model_dump()
        wp_data["tags"] = [t.name for t in wp.tags]
        wp_data["author"] = (
            {"id": wp.author.id, "username": wp.author.username, "name": wp.author.name, "avatar": wp.author.avatar}
            if wp.author
            else None
        )
        result.append(wp_data)

    return Response.success(data={"items": result, "total": total})


@router.delete("/{wallpaper_id}")
def delete_my_wallpaper(
    wallpaper_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    wp = db.query(Wallpaper).filter(Wallpaper.id == wallpaper_id).first()
    if not wp:
        raise BusinessException(message="壁纸不存在")
    if wp.user_id != current_user.id:
        raise BusinessException(message="无权删除他人的壁纸", code=403)

    db.delete(wp)
    db.commit()
    return Response.success(message="删除成功")


# 获取我收藏的壁纸（必须放在 /{wallpaper_id} 前面！）
@router.get("/favorites")
def get_my_favorites(
    page: int = 1,
    page_size: int = 10,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # 联表查询：Wallpaper 表 join Favorite 表
    query = (
        db.query(Wallpaper)
        .join(Favorite, Favorite.wallpaper_id == Wallpaper.id)
        .filter(Favorite.user_id == current_user.id)
    )

    total = query.count()

    # 按照收藏时间或图片时间倒序，这里我们假设按壁纸创建时间倒序
    items = (
        query.order_by(Wallpaper.create_time.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    result = []
    for wp in items:
        wp_data = WallpaperResponse.model_validate(wp).model_dump()
        wp_data["tags"] = [t.name for t in wp.tags]
        wp_data["author"] = (
            {"id": wp.author.id, "username": wp.author.username, "name": wp.author.name, "avatar": wp.author.avatar}
            if wp.author
            else None
        )
        # 既然是在我的收藏里，直接标记为已收藏
        wp_data["favorited"] = True
        result.append(wp_data)

    return Response.success(data={"items": result, "total": total})


@router.post("/{wallpaper_id}/favorite")
def toggle_favorite(
    wallpaper_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # 1. 查壁纸
    wp = db.query(Wallpaper).filter(Wallpaper.id == wallpaper_id).first()
    if not wp:
        raise BusinessException(message="壁纸不存在")

    # 2. 查是否已经收藏
    fav = (
        db.query(Favorite)
        .filter(Favorite.user_id == current_user.id, Favorite.wallpaper_id == wp.id)
        .first()
    )

    if fav:
        # 如果已经收藏了，就取消收藏
        db.delete(fav)
        wp.favorite_count = max(0, wp.favorite_count - 1)
        db.commit()
        return Response.success(message="已取消收藏")
    else:
        # 如果没收藏，就添加收藏
        new_fav = Favorite(user_id=current_user.id, wallpaper_id=wp.id)
        db.add(new_fav)
        wp.favorite_count += 1
        db.commit()
        return Response.success(message="收藏成功")


@router.post("/{wallpaper_id}/like")
def toggle_like(
    wallpaper_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # 1. 查壁纸
    wp = db.query(Wallpaper).filter(Wallpaper.id == wallpaper_id).first()
    if not wp:
        raise BusinessException(message="壁纸不存在")

    # 2. 查是否已经点赞
    like = (
        db.query(Like)
        .filter(Like.user_id == current_user.id, Like.wallpaper_id == wp.id)
        .first()
    )

    if like:
        # 已经点过赞，取消点赞
        db.delete(like)
        wp.like_count = max(0, wp.like_count - 1)
        db.commit()
        return Response.success(message="已取消点赞")
    else:
        # 没点过赞，添加点赞记录
        new_like = Like(user_id=current_user.id, wallpaper_id=wp.id)
        db.add(new_like)
        wp.like_count += 1
        db.commit()
        return Response.success(message="点赞成功")


# 2. 上传壁纸
@router.post("")
def upload_wallpaper(
    file: UploadFile = File(...),
    title: str = Form(...),
    description: str = Form(""),
    tags: str = Form(""),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not file.filename:
        raise BusinessException(message="文件名不能为空")

    original_name = os.path.basename(file.filename)
    ext = Path(original_name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise BusinessException(message=f"不支持的文件后缀:{ext}")
    if file.size and file.size > MAX_FILE_SIZE:
        raise BusinessException(
            message=f"文件大小不能超过{MAX_FILE_SIZE // 1024 // 1024}MB"
        )

    disk_name = f"{int(time.time() * 1000)}_{uuid.uuid4().hex[:8]}{ext}"
    save_path = UPLOAD_DIR / disk_name
    with open(save_path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    url = f"/uploads/{disk_name}"

    # 列表/卡片用缩略图，详情页和下载仍然用 url 原图
    thumb_url = url
    thumb_file = make_thumbnail(save_path)
    if thumb_file:
        thumb_url = f"/uploads/{thumb_file.name}"

    wp = Wallpaper(
        title=title,
        description=description,
        url=url,
        thumb_url=thumb_url,
        user_id=current_user.id,
        status="pending",
    )

    if tags:
        for name in [t.strip() for t in tags.split(",") if t.strip()]:
            tag = db.query(Tag).filter(Tag.name == name).first()
            if not tag:
                tag = Tag(name=name)
                db.add(tag)
                db.flush()
            wp.tags.append(tag)

    db.add(wp)
    db.commit()
    db.refresh(wp)

    return Response.success(
        message="上传成功", data={"id": wp.id, "url": url, "thumb_url": thumb_url}
    )


# 1. 获取待审核的壁纸列表（只有管理员能看）
@router.get("/admin/pending")
def get_pending_wallpapers(
    page: int = 1,
    page_size: int = 10,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    query = db.query(Wallpaper).filter(Wallpaper.status == "pending")
    total = query.count()
    items = (
        query.order_by(Wallpaper.create_time.asc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    result = []
    for wp in items:
        wp_data = WallpaperResponse.model_validate(wp).model_dump()
        wp_data["tags"] = [t.name for t in wp.tags]
        # 把上传者的名字也带上，方便管理员看
        wp_data["author_name"] = wp.author.name if wp.author else "未知"
        result.append(wp_data)

    return Response.success(data={"items": result, "total": total})


# 2. 审核壁纸（通过或拒绝）
@router.put("/admin/{wallpaper_id}/review")
def review_wallpaper(
    wallpaper_id: int,
    status: str,  # 前端传 'approved' 或 'rejected'
    reject_reason: str = "",
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    if status not in ["approved", "rejected"]:
        raise BusinessException(message="无效的审核状态")

    wp = db.query(Wallpaper).filter(Wallpaper.id == wallpaper_id).first()
    if not wp:
        raise BusinessException(message="壁纸不存在")

    wp.status = status
    if status == "rejected":
        wp.reject_reason = reject_reason

    db.commit()
    return Response.success(message="审核完成")


# 获取指定用户上传的壁纸列表
@router.get("/user/{user_id}")
def get_user_wallpapers(
    user_id: int, page: int = 1, page_size: int = 12, db: Session = Depends(get_db)
):
    # 只查审核通过的，且属于该用户的
    query = db.query(Wallpaper).filter(
        Wallpaper.user_id == user_id, Wallpaper.status == "approved"
    )

    total = query.count()
    items = (
        query.order_by(Wallpaper.create_time.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    result = []
    for wp in items:
        wp_data = WallpaperResponse.model_validate(wp).model_dump()
        wp_data["tags"] = [t.name for t in wp.tags]
        wp_data["author"] = (
            {
                "id": wp.author.id,
                "username": wp.author.username,
                "name": wp.author.name,
                "avatar": wp.author.avatar,
            }
            if wp.author
            else None
        )
        result.append(wp_data)

    return Response.success(data={"items": result, "total": total})


# 获取热门标签（按已通过壁纸数量倒序，同数量时最近被使用的排前面）
@router.get("/tags")
def get_hot_tags(limit: int = 30, db: Session = Depends(get_db)):
    # 联表查询，只统计 status='approved' 的壁纸；待审核的不计入
    query = (
        db.query(
            Tag.id,
            Tag.name,
            func.count(Wallpaper.id).label("count"),
            func.max(Wallpaper.create_time).label("latest_time"),
        )
        .join(wallpaper_tags, Tag.id == wallpaper_tags.c.tag_id)
        .join(Wallpaper, Wallpaper.id == wallpaper_tags.c.wallpaper_id)
        .filter(Wallpaper.status == "approved")
        .group_by(Tag.id, Tag.name)
        .order_by(
            func.count(Wallpaper.id).desc(), func.max(Wallpaper.create_time).desc()
        )
        .limit(limit)
    )

    results = query.all()

    # 格式化返回数据
    tag_list = [
        {"id": row.id, "name": row.name, "count": row.count} for row in results
    ]
    return Response.success(data=tag_list)


# 获取首页推荐壁纸（访客可访问；登录后按行为标签个性化）
@router.get("/recommend")
def get_recommend_wallpapers(
    limit: int = 12,
    seed: int | None = None,
    exclude: str | None = None,  # 逗号分隔的、当前屏已展示的壁纸 id
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_current_user_optional),
):
    exclude_ids: list[int] = []
    if exclude:
        for part in str(exclude).split(","):
            part = part.strip()
            if part.isdigit():
                exclude_ids.append(int(part))

    items = recommend_wallpapers(
        db,
        user=current_user,
        limit=limit,
        seed=seed,
        exclude_ids=exclude_ids,
    )

    result = []
    for wp in items:
        wp_data = WallpaperResponse.model_validate(wp).model_dump()
        wp_data["tags"] = [t.name for t in wp.tags]
        wp_data["author"] = (
            {
                "id": wp.author.id,
                "username": wp.author.username,
                "name": wp.author.name,
                "avatar": wp.author.avatar,
            }
            if wp.author
            else None
        )
        result.append(wp_data)

    return Response.success(data={"items": result, "total": len(result)})


# ==========================================
# 注意：以下接口必须放在所有静态路径（如 /admin/...）的最后面！
# ==========================================


@router.get("/{wallpaper_id}")
def get_wallpaper_detail(
    wallpaper_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # 1. 查壁纸
    wp = db.query(Wallpaper).filter(Wallpaper.id == wallpaper_id).first()
    if not wp:
        raise BusinessException(message="壁纸不存在或已被删除")

    # 2. 浏览量 +1（如果你需要这个功能）
    wp.view_count = (wp.view_count or 0) + 1
    history = BrowseHistory(user_id=current_user.id, wallpaper_id=wp.id)
    db.add(history)
    db.commit()
    db.refresh(wp)

    # 3. 组装数据
    wp_data = WallpaperResponse.model_validate(wp).model_dump()
    wp_data["tags"] = [t.name for t in wp.tags]

    # 补上作者信息，前端详情页需要展示
    wp_data["author"] = (
        {
            "id": wp.author.id,
            "username": wp.author.username,
            "name": wp.author.name,
            "avatar": wp.author.avatar,
        }
        if wp.author
        else None
    )

    # 4. 判断当前用户是否点赞/收藏

    is_liked = (
        db.query(Like)
        .filter(Like.user_id == current_user.id, Like.wallpaper_id == wp.id)
        .first()
    )
    is_fav = (
        db.query(Favorite)
        .filter(Favorite.user_id == current_user.id, Favorite.wallpaper_id == wp.id)
        .first()
    )

    wp_data["liked"] = bool(is_liked)
    wp_data["favorited"] = bool(is_fav)

    return Response.success(data=wp_data)


# 增加下载次数
@router.get("/{wallpaper_id}/download")
def download_wallpaper(
    wallpaper_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),  # ★ 下载必须登录
):
    wp = db.query(Wallpaper).filter(Wallpaper.id == wallpaper_id).first()
    if not wp:
        raise BusinessException(message="壁纸不存在")

    # 下载量 +1
    wp.download_count = (wp.download_count or 0) + 1

    # ★ 新增：存入下载记录
    from app.models.wallpaper import DownloadHistory

    history = DownloadHistory(user_id=current_user.id, wallpaper_id=wp.id)
    db.add(history)

    db.commit()

    return Response.success(data={"url": wp.url})


# 1. 获取评论列表（只查顶级评论，子评论通过 replies 自动带出）
@router.get("/{wallpaper_id}/comments")
def get_comments(
    wallpaper_id: int, page: int = 1, page_size: int = 20, db: Session = Depends(get_db)
):
    # 查顶级评论 (parent_id 为 null)
    query = db.query(Comment).filter(
        Comment.wallpaper_id == wallpaper_id, Comment.parent_id == None
    )
    total = query.count()

    # ★ 排序规则：先按置顶降序，再按时间倒序
    items = (
        query.order_by(Comment.is_pinned.desc(), Comment.create_time.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    return Response.success(
        data={
            "items": [
                CommentResponse.model_validate(item).model_dump() for item in items
            ],
            "total": total,
        }
    )


# 2. 发表评论/回复
@router.post("/{wallpaper_id}/comments")
def add_comment(
    wallpaper_id: int,
    data: CommentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not data.content.strip():
        raise BusinessException(message="评论内容不能为空")

    comment = Comment(
        content=data.content.strip(),
        user_id=current_user.id,
        wallpaper_id=wallpaper_id,
        parent_id=data.parent_id,
    )
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return Response.success(message="评论成功")


# 3. 置顶/取消置顶（只有壁纸作者能操作）
@router.post("/{wallpaper_id}/comments/{comment_id}/pin")
def toggle_pin_comment(
    wallpaper_id: int,
    comment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    wp = db.query(Wallpaper).filter(Wallpaper.id == wallpaper_id).first()
    if not wp or wp.user_id != current_user.id:
        raise BusinessException(message="只有壁纸作者才能置顶评论", code=403)

    comment = db.query(Comment).filter(Comment.id == comment_id).first()
    if not comment:
        raise BusinessException(message="评论不存在")

    comment.is_pinned = not comment.is_pinned
    db.commit()
    return Response.success(message="操作成功", data={"is_pinned": comment.is_pinned})


# 3. 删除评论（只能删自己的，管理员可以删任何人的）
@router.delete("/comments/{comment_id}")
def delete_comment(
    comment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    comment = db.query(Comment).filter(Comment.id == comment_id).first()
    if not comment:
        raise BusinessException(message="评论不存在")

    if comment.user_id != current_user.id and current_user.role != "admin":
        raise BusinessException(message="无权删除他人的评论", code=403)

    db.delete(comment)
    db.commit()
    return Response.success(message="删除成功")
