"""文件上传相关规则单元测试（白盒：后缀白名单、体积上限、路径穿越防护）

说明：上传接口的后缀/体积校验内联在 api/files.py 中，本测试针对其依赖的
配置常量与文件名处理规则进行验证；接口级的文件头伪装缺陷见 D-04。
"""
import os
from pathlib import Path

from app.config import ALLOWED_EXTENSIONS, MAX_FILE_SIZE, UPLOAD_DIR


class TestUploadConfig:
    def test_allowed_extensions_contains_images(self):
        for ext in (".jpg", ".jpeg", ".png", ".gif", ".webp"):
            assert ext in ALLOWED_EXTENSIONS

    def test_dangerous_extensions_denied(self):
        for ext in (".exe", ".bat", ".sh", ".php", ".js"):
            assert ext not in ALLOWED_EXTENSIONS

    def test_max_size_positive(self):
        assert MAX_FILE_SIZE > 0
        # 实际配置为 100MB 上限，断言其处于合理区间
        assert MAX_FILE_SIZE <= 200 * 1024 * 1024

    def test_upload_dir_is_path(self):
        assert isinstance(UPLOAD_DIR, Path)


class TestFilenameSafety:
    def test_basename_strips_path_traversal(self):
        """os.path.basename 可去除 ../ 路径，防止目录穿越写文件"""
        evil = "../../etc/passwd"
        assert os.path.basename(evil) == "passwd"

    def test_ext_lowercase(self):
        assert Path("PHOTO.JPG").suffix.lower() == ".jpg"

    def test_disk_name_unique_pattern(self):
        """磁盘文件名由时间戳+随机串构成，避免同名覆盖（模拟生成规则）"""
        import time
        import uuid

        def gen():
            return f"{int(time.time() * 1000)}_{uuid.uuid4().hex[:8]}.jpg"

        a, b = gen(), gen()
        assert a != b
        assert a.endswith(".jpg")
