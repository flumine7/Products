from sqlalchemy import create_engine, JSON
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from sqlalchemy import Column, Integer, String

from db_config import DB_URL

SQLALCHEMY_DATABASE_URL = DB_URL

engine = create_engine(
    SQLALCHEMY_DATABASE_URL
)


class Base(DeclarativeBase): pass


class Base(DeclarativeBase): pass


class Product(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    description = Column(String)
    params = Column(JSON)


class Params(Base):
    __tablename__ = "parameters"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    description = Column(String)
    dimension = Column(String)
    values = Column(JSON)


SessionLocal = sessionmaker(autoflush=False, bind=engine)
