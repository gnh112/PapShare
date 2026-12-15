from sqlalchemy.orm import sessionmaker,Mapped,mapped_column,DeclarativeBase
from sqlalchemy import create_engine,DateTime
from app.config import settings
from datetime import datetime

engine=create_engine(settings.DATABASE_URL)

SessionLocal=sessionmaker(bind=engine,autoflush=False)

def get_db():
    db=SessionLocal()
    try:
        yield db
    finally:
        db.close()

class Base(DeclarativeBase):
    id:Mapped[int] = mapped_column(primary_key=True,autoincrement=True)
    create_time:Mapped[datetime] = mapped_column(DateTime,default=datetime.now,comment="创建时间")
    update_time:Mapped[datetime] = mapped_column(DateTime,default=datetime.now,comment="更新时间")

    
