from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from sqlalchemy_utils import database_exists, create_database

DATABASE_URL = "mysql+pymysql://root:111333@localhost:3306/Smart_Home_Plans"

engine = create_engine(DATABASE_URL, pool_pre_ping=True)

if not database_exists(DATABASE_URL):
    create_database(DATABASE_URL)

Base = declarative_base()

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()