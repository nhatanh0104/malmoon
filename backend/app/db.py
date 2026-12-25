from collections.abc import Iterator

from sqlalchemy import inspect, text
from sqlmodel import Session, SQLModel, create_engine

from app.config import settings

engine = create_engine(f"sqlite:///{settings.data_dir / 'korean.db'}")


# create_all never alters existing tables, so columns added later are listed here: (table, column, SQL type and default).
ADDED_COLUMNS = [
    ("chatsession", "mission", "VARCHAR NOT NULL DEFAULT ''"),
    ("chatsession", "goals_done", "VARCHAR NOT NULL DEFAULT ''"),
    ("attempt", "method", "VARCHAR NOT NULL DEFAULT 'azure'"),
    ("chatmessage", "corrected_ko", "VARCHAR NOT NULL DEFAULT ''"),
]


def add_missing_columns(engine) -> None:
    with engine.begin() as conn:
        for table, column, ddl in ADDED_COLUMNS:
            if column not in {c["name"] for c in inspect(conn).get_columns(table)}:
                conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {column} {ddl}"))


def init_db() -> None:
    from app import models  # noqa: F401  (registers tables)

    SQLModel.metadata.create_all(engine)
    add_missing_columns(engine)


def get_session() -> Iterator[Session]:
    with Session(engine) as session:
        yield session
