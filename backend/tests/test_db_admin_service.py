"""管理员通用数据管理服务测试（SQLite 内存库，开启外键约束）。"""
import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from app.common.exception import BusinessException
from app.database import Base
from app.models import (  # noqa: F401  确保所有表注册到 metadata
    User,
    Wallpaper,
    Tag,
    wallpaper_tags,
)
from app.service import db_admin_service as svc
from app.utils.password import verify_password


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

    admin = User(
        username="admin", password="x", name="管理员", role="admin",
        status=1, email="admin@example.com",
    )
    alice = User(
        username="alice", password="x", name="爱丽丝", role="user",
        status=1, email="alice@example.com",
    )
    session.add_all([admin, alice])
    session.commit()
    yield session
    session.close()


def _uid(db, username):
    return db.query(User).filter_by(username=username).first().id


class TestMetadata:
    def test_list_tables_contains_core_tables(self, db):
        names = [t["name"] for t in svc.list_tables()]
        assert "users" in names
        assert "wallpapers" in names
        assert "tags" in names
        assert "wallpaper_tags" in names

    def test_column_meta_has_fk_and_type(self, db):
        users = next(t for t in svc.list_tables() if t["name"] == "users")
        pwd = next(c for c in users["columns"] if c["name"] == "password")
        assert pwd["password"] is True
        assert pwd["type"] == "string"

        wp = next(t for t in svc.list_tables() if t["name"] == "wallpapers")
        user_id = next(c for c in wp["columns"] if c["name"] == "user_id")
        assert user_id["fk"] == {"ref_table": "users", "ref_column": "id"}

        pinned = next(c for c in wp["columns"] if c["name"] == "status")
        assert pinned["type"] == "string"

    def test_unknown_table_raises(self, db):
        with pytest.raises(BusinessException) as exc:
            svc.list_rows(db, "not_a_table")
        assert exc.value.code == 404


class TestRead:
    def test_list_rows_pagination_and_mask(self, db):
        result = svc.list_rows(db, "users", page=1, page_size=1)
        assert result["total"] == 2
        assert len(result["items"]) == 1
        assert result["items"][0]["password"] == svc.PASSWORD_MASK

    def test_keyword_search(self, db):
        result = svc.list_rows(db, "users", keyword="alice")
        assert result["total"] == 1
        assert result["items"][0]["username"] == "alice"

    def test_options(self, db):
        options = svc.table_options(db, "users")
        assert len(options) == 2
        assert all("value" in o and "label" in o for o in options)


class TestCreate:
    def test_create_user_hashes_password(self, db):
        result = svc.create_row(
            db,
            "users",
            {
                "username": "bob",
                "password": "secret123",
                "name": "鲍勃",
                "role": "user",
                "status": 1,
            },
        )
        uid = result["pk"]["id"]
        user = db.get(User, uid)
        assert user.username == "bob"
        assert user.password != "secret123"
        assert verify_password("secret123", user.password)

    def test_create_duplicate_username(self, db):
        with pytest.raises(BusinessException, match="唯一约束"):
            svc.create_row(
                db,
                "users",
                {
                    "username": "alice",
                    "password": "secret123",
                    "name": "重复",
                    "role": "user",
                    "status": 1,
                },
            )

    def test_create_missing_required(self, db):
        with pytest.raises(BusinessException):
            svc.create_row(db, "users", {"username": "nodata"})

    def test_create_with_bad_fk_rejected(self, db):
        tag = Tag(name="风景")
        db.add(tag)
        db.commit()
        with pytest.raises(BusinessException, match="外键"):
            svc.create_row(
                db, "wallpaper_tags",
                {"wallpaper_id": 999, "tag_id": tag.id},
            )

    def test_composite_pk_create_and_delete(self, db):
        uid = _uid(db, "alice")
        tag = Tag(name="风景")
        wp = Wallpaper(
            title="测试图", url="/a.jpg", thumb_url="/a_thumb.jpg",
            user_id=uid, status="approved",
        )
        db.add_all([tag, wp])
        db.commit()

        svc.create_row(
            db, "wallpaper_tags",
            {"wallpaper_id": wp.id, "tag_id": tag.id},
        )
        rows = svc.list_rows(db, "wallpaper_tags")
        assert rows["total"] == 1

        svc.delete_row(
            db, "wallpaper_tags",
            {"wallpaper_id": wp.id, "tag_id": tag.id},
        )
        assert svc.list_rows(db, "wallpaper_tags")["total"] == 0

    def test_create_tag_success(self, db):
        svc.create_row(db, "tags", {"name": "二次元"})
        assert db.query(Tag).filter_by(name="二次元").count() == 1


class TestUpdate:
    def test_update_name(self, db):
        uid = _uid(db, "alice")
        svc.update_row(db, "users", {"id": uid}, {"name": "新名字"})
        user = db.get(User, uid)
        assert user.name == "新名字"

    def test_password_mask_keeps_hash(self, db):
        uid = _uid(db, "alice")
        old_hash = db.get(User, uid).password
        svc.update_row(
            db, "users", {"id": uid},
            {"name": "改名", "password": svc.PASSWORD_MASK},
        )
        assert db.get(User, uid).password == old_hash

    def test_password_empty_keeps_hash(self, db):
        uid = _uid(db, "alice")
        old_hash = db.get(User, uid).password
        svc.update_row(
            db, "users", {"id": uid},
            {"name": "改名2", "password": ""},
        )
        assert db.get(User, uid).password == old_hash

    def test_password_new_value_hashed(self, db):
        uid = _uid(db, "alice")
        svc.update_row(
            db, "users", {"id": uid}, {"password": "brandnew123"}
        )
        assert verify_password("brandnew123", db.get(User, uid).password)

    def test_primary_key_in_values_ignored(self, db):
        uid = _uid(db, "alice")
        svc.update_row(
            db, "users", {"id": uid}, {"id": 999, "name": "尝试改主键"}
        )
        assert db.get(User, uid).name == "尝试改主键"
        assert db.get(User, 999) is None

    def test_update_missing_row(self, db):
        with pytest.raises(BusinessException) as exc:
            svc.update_row(db, "users", {"id": 99999}, {"name": "x"})
        assert exc.value.code == 404

    def test_update_without_pk(self, db):
        with pytest.raises(BusinessException, match="主键"):
            svc.update_row(db, "users", {}, {"name": "x"})


class TestDelete:
    def test_delete_row(self, db):
        svc.create_row(
            db, "tags", {"name": "待删除"},
        )
        tag = db.query(Tag).filter_by(name="待删除").first()
        svc.delete_row(db, "tags", {"id": tag.id})
        assert db.query(Tag).filter_by(name="待删除").first() is None

    def test_delete_user_cascades_wallpapers(self, db):
        # 模型中外键均为 ON DELETE CASCADE：删除用户会级联删除其壁纸
        uid = _uid(db, "alice")
        wp = Wallpaper(
            title="测试图",
            url="/a.jpg",
            thumb_url="/a_thumb.jpg",
            user_id=uid,
            status="approved",
        )
        db.add(wp)
        db.commit()
        wid = wp.id

        svc.delete_row(db, "users", {"id": uid})

        assert db.get(User, uid) is None
        assert db.get(Wallpaper, wid) is None

    def test_delete_missing_row(self, db):
        with pytest.raises(BusinessException) as exc:
            svc.delete_row(db, "tags", {"id": 99999})
        assert exc.value.code == 404

