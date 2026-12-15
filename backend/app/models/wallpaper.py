from app.database import Base
from sqlalchemy import (
    String,
    Text,
    ForeignKey,
    Table,
    Column,
    Integer,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, backref, mapped_column, relationship
from typing import List
from app.models.user import User

# 1. 壁纸与标签的多对多关联表
wallpaper_tags = Table(
    "wallpaper_tags",
    Base.metadata,
    Column(
        "wallpaper_id",
        Integer,
        ForeignKey("wallpapers.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "tag_id", Integer, ForeignKey("tags.id", ondelete="CASCADE"), primary_key=True
    ),
)


# 2. 标签表
class Tag(Base):
    __tablename__ = "tags"
    name: Mapped[str] = mapped_column(
        String(50), unique=True, index=True, comment="标签名"
    )


# 3. 壁纸主表
class Wallpaper(Base):
    __tablename__ = "wallpapers"

    title: Mapped[str] = mapped_column(String(50), comment="标题")
    description: Mapped[str | None] = mapped_column(Text, default="", comment="描述")
    # 状态：pending(待审核), approved(已通过), rejected(未通过)
    status: Mapped[str] = mapped_column(
        String(20), default="pending", comment="审核状态"
    )
    reject_reason: Mapped[str | None] = mapped_column(String(255), comment="拒绝原因")

    # 上传者
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), comment="上传者ID"
    )
    author: Mapped["User"] = relationship("User")

    # 标签
    tags: Mapped[List["Tag"]] = relationship(
        secondary=wallpaper_tags, backref="wallpapers"
    )

    # 统计数据
    like_count: Mapped[int] = mapped_column(default=0, comment="点赞数")
    favorite_count: Mapped[int] = mapped_column(default=0, comment="收藏数")
    download_count: Mapped[int] = mapped_column(default=0, comment="下载数")
    view_count: Mapped[int] = mapped_column(default=0, comment="浏览数")
    url: Mapped[str] = mapped_column(String(500), comment="原图地址")
    thumb_url: Mapped[str] = mapped_column(String(500), comment="缩略图地址")


# 4. 点赞表
class Like(Base):
    __tablename__ = "likes"
    __table_args__ = (UniqueConstraint("user_id", "wallpaper_id", name="uq_like"),)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    wallpaper_id: Mapped[int] = mapped_column(
        ForeignKey("wallpapers.id", ondelete="CASCADE")
    )


# 5. 收藏表
class Favorite(Base):
    __tablename__ = "favorites"
    __table_args__ = (UniqueConstraint("user_id", "wallpaper_id", name="uq_favorite"),)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    wallpaper_id: Mapped[int] = mapped_column(
        ForeignKey("wallpapers.id", ondelete="CASCADE")
    )


# 6. 浏览记录表
class BrowseHistory(Base):
    __tablename__ = "browse_histories"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    wallpaper_id: Mapped[int] = mapped_column(
        ForeignKey("wallpapers.id", ondelete="CASCADE")
    )


# 7. 下载记录表
class DownloadHistory(Base):
    __tablename__ = "download_histories"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    wallpaper_id: Mapped[int] = mapped_column(
        ForeignKey("wallpapers.id", ondelete="CASCADE")
    )


# 8. 评论表
class Comment(Base):
    __tablename__ = "comments"
    content: Mapped[str] = mapped_column(Text, comment="评论内容")
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    wallpaper_id: Mapped[int] = mapped_column(
        ForeignKey("wallpapers.id", ondelete="CASCADE")
    )
    # 新增：如果是回复别人，记录父评论的ID
    parent_id: Mapped[int | None] = mapped_column(
        ForeignKey("comments.id", ondelete="CASCADE"), nullable=True
    )
    # 新增：是否置顶（只有壁纸作者能操作）
    is_pinned: Mapped[bool] = mapped_column(default=False, comment="是否置顶")
    # 关联用户，方便返回评论者的名字和头像
    user: Mapped["User"] = relationship("User")
    # 自关联，方便查出这条评论下的所有回复
    replies: Mapped[list["Comment"]] = relationship(
        "Comment",
        backref=backref("parent", remote_side="Comment.id"),
        cascade="all, delete-orphan",
    )
