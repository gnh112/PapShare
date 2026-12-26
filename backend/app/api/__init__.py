from fastapi import APIRouter

from app.api.auth import router as auth_router
from app.api.user import router as user_router
from app.api.wallpaper import router as wallpaper_router
from app.api.files import router as files_router
from app.api.db_admin import router as db_admin_router

api = APIRouter(prefix="/api")
api.include_router(auth_router)
api.include_router(user_router)
api.include_router(wallpaper_router)
api.include_router(files_router)
api.include_router(db_admin_router)
