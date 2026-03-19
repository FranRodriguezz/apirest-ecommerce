from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

# Por ahora se usa SQLite (un archivo local) para poder desarrollar rápido.
SQLALCHEMY_DATABASE_URL = "sqlite:///./ecommerce.db"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()