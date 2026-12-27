import os

import pytest
from PyQt5.QtWidgets import QApplication
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import database


@pytest.fixture(scope="session")
def qapp():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    return QApplication.instance() or QApplication([])


@pytest.fixture
def clean_db(monkeypatch):
    with create_engine("sqlite:///:memory:").connect() as connection:
        monkeypatch.setattr(database, "engine", connection.engine)
        monkeypatch.setattr(database, "Session", sessionmaker(bind=connection.engine))
        database.init_db()
        yield
    connection.engine.dispose()
