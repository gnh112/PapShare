import shutil
import os, time, uuid
from pathlib import Path

from fastapi import APIRouter, File, UploadFile


from app.common.exception import BusinessException
from app.common.response import Response
from app.config import ALLOWED_EXTENSIONS, MAX_FILE_SIZE, UPLOAD_DIR
from app.schemas.file import FileResponse

router = APIRouter(prefix="/files", tags=["文件管理"])


@router.post("/upload")
def upload(file: UploadFile = File(...)):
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

    real_size = os.path.getsize(save_path)
    if real_size > MAX_FILE_SIZE:
        os.remove(save_path)
        raise BusinessException(
            message=f"文件大小不能超过{MAX_FILE_SIZE // 1024 // 1024}MB"
        )

    return Response.success(
        data=FileResponse(
            original_name=original_name,
            disk_name=disk_name,
            size=real_size,
            url=f"/uploads/{disk_name}",
        )
    )
