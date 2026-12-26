"""首页推荐服务测试（SQLite 内存库，开启外键约束）。"""
from datetime import datetime

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.models import User, Wallpaper, Tag, Favorite, BrowseHistory
from app.service import recommend_service as svc


@pytest.fixture
def db():
    engine = create_engine("sqlite:///:memory:")

    @event.listens_for(engine, "connect")
    def _enable_fk(dbapi_conn, _):
        cur = dbapi_conn.cursor()
        cur.execute("PRAGMA foreign_keys=ON")
        cur.close()

    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, autoflush=False)
    session = Session()

    user = User(
        username="alice", password="x", name="爱丽丝", role="user",
        status=1, email="alice@example.com",
    )
    session.add(user)
    session.commit()
    yield session
    session.close()


def _user(db):
    return db.query(User).filter_by(username="alice").first()


def _make_wp(db, title, tags=(), status="approved", like=0, fav=0, dl=0, view=0,
             create_time=None):
    wp = Wallpaper(
        title=title,
        url=f"/uploads/{title}.jpg",
        thumb_url=f"/uploads/thumb_{title}.jpg",
        user_id=_user(db).id,
        status=status,
        like_count=like,
        favorite_count=fav,
        download_count=dl,
        view_count=view,
    )
    for name in tags:
        tag = db.query(Tag).filter_by(name=name).first()
        if tag is None:
            tag = Tag(name=name)
            db.add(tag)
            db.flush()
        wp.tags.append(tag)
    db.add(wp)
    db.commit()
    db.refresh(wp)
    if create_time is not None:
        wp.create_time = create_time
        db.commit()
    return wp


class TestRecommend:
    def test_empty_db(self, db):
        assert svc.recommend_wallpapers(db) == []

    def test_only_approved_and_limit(self, db):
        _make_wp(db, "w1")
        _make_wp(db, "w2")
        _make_wp(db, "w3")
        _make_wp(db, "pending", status="pending")

        result = svc.recommend_wallpapers(db, limit=2, seed=1)
        assert len(result) == 2
        assert all(w.status == "approved" for w in result)

    def test_guest_prefers_hot(self, db):
        same_time = datetime.now()
        hot = _make_wp(db, "动漫热榜", tags=("动漫",), like=100, create_time=same_time)
        cold = _make_wp(db, "风景冷门", tags=("风景",), create_time=same_time)

        result = svc.recommend_wallpapers(db, seed=42)
        assert result[0].id == hot.id
        assert cold.id in [w.id for w in result]

    def test_personalized_favorite_tag_ranks_first(self, db):
        same_time = datetime.now()
        fj = _make_wp(db, "风景", tags=("风景",), create_time=same_time)
        dm = _make_wp(db, "动漫", tags=("动漫",), like=100, create_time=same_time)

        # 用户收藏了一张风景壁纸，形成“风景”偏好
        db.add(Favorite(user_id=_user(db).id, wallpaper_id=fj.id))
        db.commit()

        result = svc.recommend_wallpapers(db, user=_user(db), seed=7)
        assert result[0].id == fj.id
        assert dm.id in [w.id for w in result]

    def test_browse_history_also_builds_preference(self, db):
        same_time = datetime.now()
        fj = _make_wp(db, "风景", tags=("风景",), create_time=same_time)
        _make_wp(db, "动漫", tags=("动漫",), create_time=same_time)

        db.add(BrowseHistory(user_id=_user(db).id, wallpaper_id=fj.id))
        db.commit()

        result = svc.recommend_wallpapers(db, user=_user(db), seed=3)
        assert result[0].id == fj.id

    def test_seed_deterministic(self, db):
        for i in range(5):
            _make_wp(db, f"w{i}", like=i)

        first = [w.id for w in svc.recommend_wallpapers(db, seed=123)]
        second = [w.id for w in svc.recommend_wallpapers(db, seed=123)]
        assert first == second

    def test_exclude_ids_skips_current_batch(self, db):
        for i in range(4):
            _make_wp(db, f"w{i}", like=i, create_time=datetime.now())

        first = svc.recommend_wallpapers(db, limit=2, seed=9)
        excluded = {first[0].id}
        second = svc.recommend_wallpapers(
            db, limit=2, seed=9, exclude_ids=list(excluded)
        )
        assert len(second) == 2
        assert all(w.id not in excluded for w in second)

    def test_partial_exclude_does_not_refill_seen(self, db):
        for i in range(3):
            _make_wp(db, f"w{i}")

        ordered = svc.recommend_wallpapers(db, limit=10, seed=5)
        excluded = {w.id for w in ordered[:2]}
        result = svc.recommend_wallpapers(
            db, limit=10, seed=5, exclude_ids=list(excluded)
        )
        # 只剩 1 张未看时只返回这 1 张，不把已排除的两张补回尾部
        assert len(result) == 1
        assert result[0].id not in excluded

    def test_exclude_all_falls_back_to_fill(self, db):
        for i in range(3):
            _make_wp(db, f"w{i}")

        all_ids = [w.id for w in svc.recommend_wallpapers(db, limit=3, seed=1)]
        result = svc.recommend_wallpapers(
            db, limit=2, seed=1, exclude_ids=all_ids
        )
        # 全部被排除时回退用已展示内容补足，仍返回 limit 条而不是空
        assert len(result) == 2

    def test_limit_is_clamped(self, db):
        for i in range(3):
            _make_wp(db, f"w{i}")

        assert len(svc.recommend_wallpapers(db, limit=0)) == 1
        assert len(svc.recommend_wallpapers(db, limit=1000)) == 3
