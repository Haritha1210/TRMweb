"""Lightweight SQLite migrations for new columns."""
from sqlalchemy import inspect, text

from app.database import engine


def run_migrations():
    inspector = inspect(engine)
    if not inspector.has_table("candidate_profiles"):
        return
    columns = {c["name"] for c in inspector.get_columns("candidate_profiles")}
    with engine.begin() as conn:
        if "tools" not in columns:
            conn.execute(text("ALTER TABLE candidate_profiles ADD COLUMN tools JSON"))
