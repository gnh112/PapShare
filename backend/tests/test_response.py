"""统一响应体单元测试（白盒：success/error/分页模型）"""
from app.common.response import Response, PageResponse


class TestResponse:
    def test_success_default(self):
        r = Response.success()
        assert r.code == 200
        assert r.message == "请求成功"
        assert r.data is None

    def test_success_with_data(self):
        r = Response.success(message="上传成功", data={"id": 1})
        assert r.code == 200
        assert r.message == "上传成功"
        assert r.data == {"id": 1}

    def test_error_custom_code(self):
        r = Response.error(code=403, message="无权限")
        assert r.code == 403
        assert r.message == "无权限"
        assert r.data is None

    def test_error_default_500(self):
        r = Response.error()
        assert r.code == 500

    def test_response_serializable(self):
        r = Response.success(data={"a": 1})
        dumped = r.model_dump()
        assert dumped == {"code": 200, "message": "请求成功", "data": {"a": 1}}


class TestPageResponse:
    def test_default_empty(self):
        p = PageResponse()
        assert p.list == []
        assert p.total == 0

    def test_with_items(self):
        p = PageResponse(list=[{"id": 1}], total=1)
        assert p.total == 1
        assert p.list[0]["id"] == 1
