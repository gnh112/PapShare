import os
from fastapi.staticfiles import StaticFiles
from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from app.config import UPLOAD_DIR
from app.database import Base, engine
from app.api import api
from starlette.middleware.cors import CORSMiddleware
from app.common.exception import (
    BusinessException,
    business_exception_handler,
    http_exception_handler,
    validation_exception_handler,
    global_exception_handler,
)

origins = ["http://127.0.0.1:5173"]
Base.metadata.create_all(bind=engine)
app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,  # 允许的前端源
    allow_credentials=True,  # 允许前端携带 Authorization token
    allow_methods=["*"],  # 允许所有请求方法 GET POST DELETE OPTIONS
    allow_headers=["*"],  # 允许所有请求头
)
# 挂载静态的文件目录
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="upload")
os.makedirs("uploads", exist_ok=True)
app.mount("/static", StaticFiles(directory="uploads"), name="static")

app.include_router(api)

# 注册异常处理器
app.add_exception_handler(BusinessException, business_exception_handler)
app.add_exception_handler(HTTPException, http_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(Exception, global_exception_handler)


@app.get("/")
def home():
    return {"message": "gnh"}
