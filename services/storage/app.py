import os

from flask import Flask, jsonify

from dotenv import load_dotenv

from database import db, migrate

load_dotenv()

app = Flask(__name__)
app.config.from_prefixed_env("STORAGE")
if not app.config.get("PORT"):
    app.config["PORT"] = 2103

app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get(
    "DATABASE_URL", "sqlite:////app/instance/teacher.db"
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db.init_app(app)
migrate.init_app(app, db)

import models  # noqa: E402, F401

from data_api import data_bp  # noqa: E402
from file_api import file_bp  # noqa: E402

app.register_blueprint(data_bp)
app.register_blueprint(file_bp)


@app.route("/api/storage/health")
def health():
    return jsonify({"status": "ok"})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=app.config["PORT"])
