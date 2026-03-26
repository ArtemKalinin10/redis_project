import os

from dotenv import load_dotenv
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase


load_dotenv()
URL = os.getenv("DATABASE_URL")


class Base(DeclarativeBase):
    pass

engine = create_async_engine(url=URL, echo=True)
AsyncSession = async_sessionmaker(bind=engine, expire_on_commit=False)

async def create_session():
    async with AsyncSession() as session:
        yield session
