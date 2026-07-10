import os
from datetime import datetime, timezone

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from bcrypt import hashpw, gensalt
from database import db
from models import Template, Topic, User

DEFAULT_CSS = """\
body { font-family: 'Segoe UI', system-ui, sans-serif; line-height: 1.6; color: #222; max-width: 800px; margin: 0 auto; padding: 2rem; }
h1 { font-size: 2rem; margin-top: 2rem; margin-bottom: 1rem; }
h2 { font-size: 1.5rem; margin-top: 1.5rem; margin-bottom: 0.75rem; }
h3 { font-size: 1.2rem; margin-top: 1.2rem; margin-bottom: 0.6rem; }
p { margin-bottom: 1rem; }
pre { background: #f5f5f5; padding: 1rem; border-radius: 6px; overflow-x: auto; }
code { font-family: 'JetBrains Mono', 'Fira Code', monospace; font-size: 0.9em; }
"""


def seed():
    db_url = os.environ.get("DATABASE_URL", "sqlite:////app/instance/teacher.db")
    engine = create_engine(db_url)
    session = Session(engine)
    try:
        if session.query(User).first() is None:
            username = os.environ.get("ADMIN_USERNAME", "admin")
            password = os.environ.get("ADMIN_PASSWORD", "admin")
            password_hash = hashpw(password.encode("utf-8"), gensalt()).decode("utf-8")
            session.add(User(
                username=username,
                password_hash=password_hash,
                created_at=datetime.now(timezone.utc),
            ))

        if session.query(Template).first() is None:
            session.add(Template(
                name="Стандартная методичка",
                description="Базовый шаблон для методических руководств",
                material_type="method_guide",
                css=DEFAULT_CSS,
            ))

        if session.query(Topic).first() is None:
            session.add(Topic(
                name="Без темы",
                description="Материалы без привязки к теме",
                parent_id=None,
            ))

        session.commit()
        print("[seed] Seed data created")
    finally:
        session.close()


if __name__ == "__main__":
    seed()
