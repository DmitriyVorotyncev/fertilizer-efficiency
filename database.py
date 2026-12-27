import sys
from pathlib import Path

from sqlalchemy import Column, Float, Integer, String, create_engine, select
from sqlalchemy.engine import URL
from sqlalchemy.orm import DeclarativeBase, sessionmaker


FERTILIZERS = {
    "Азотные": (120, 45),
    "Фосфорные": (80, 60),
    "Калийные": (100, 50),
}

APP_PATH = Path(sys.executable) if getattr(sys, "frozen", False) else Path(__file__)
DB_PATH = APP_PATH.resolve().with_name("harvest.db")
engine = create_engine(URL.create("sqlite", database=str(DB_PATH)))
Session = sessionmaker(bind=engine)


class Base(DeclarativeBase):
    pass


class Record(Base):
    __tablename__ = "records"

    id = Column(Integer, primary_key=True)
    fertilizer = Column(String, nullable=False)
    year = Column(Integer, nullable=False)
    area = Column(Float, nullable=False)
    rate = Column(Float, nullable=False)
    increase = Column(Float, nullable=False)
    demand = Column(Float, nullable=False)
    cost = Column(Float, nullable=False)


def init_db():
    Base.metadata.create_all(engine)


def save_record(values):
    with Session.begin() as session:
        record = Record(**values)
        session.add(record)
        session.flush()
        return record.id


def get_years():
    query = select(Record.year).distinct().order_by(Record.year.desc())
    with Session() as session:
        return session.scalars(query).all()


def get_records(fertilizer=None, year=None):
    query = select(Record).order_by(Record.year, Record.id)
    if fertilizer is not None:
        query = query.where(Record.fertilizer == fertilizer)
    if year is not None:
        query = query.where(Record.year == year)
    with Session() as session:
        return session.scalars(query).all()
