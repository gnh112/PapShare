from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    DATABASE_URL: str
    SERVER_BASE_URL: str
    JWT_SECRET_KEY: str
    JWT_EXPIRE_HOURS: int
    JWT_ALGORITHM: str

    # ===== 密码找回：SMTP 邮件服务（均可选，留空则不真实发信）=====
    # SMTP_SECURITY: ssl（465 端口）/ starttls（587 端口）/ none（不加密）
    SMTP_HOST: str = ""
    SMTP_PORT: int = 465
    SMTP_SECURITY: str = "ssl"
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM: str = ""
    # 验证码有效期（分钟）、同一邮箱重发间隔（秒）、最大错误尝试次数
    RESET_CODE_EXPIRE_MINUTES: int = 10
    RESET_CODE_RESEND_SECONDS: int = 60
    RESET_CODE_MAX_ATTEMPTS: int = 5
    # 开发模式：未配置 SMTP 时是否允许接口直接返回验证码（生产环境必须为 false）
    RESET_CODE_ECHO: bool = False

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env", env_file_encoding="utf-8", extra="ignore"
    )


settings = Settings()

UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
MAX_FILE_SIZE = 100 * 1024 * 1024  # 100M

ALLOWED_EXTENSIONS = {
    ".jpg",
    ".jpeg",
    ".png",
    ".gif",
    ".webp",
    ".pdf",
    ".doc",
    ".docx",
    ".xls",
    ".xlsx",
    ".zip",
}
