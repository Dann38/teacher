import os
from datetime import timedelta

from flask import Flask, jsonify, request
from flask_cors import CORS
from flask_jwt_extended import JWTManager, verify_jwt_in_request
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
CORS(app)

app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "change-me")
app.config["JWT_SECRET_KEY"] = os.environ.get("JWT_SECRET_KEY", "change-me")
app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(hours=1)
app.config["JWT_REFRESH_TOKEN_EXPIRES"] = timedelta(days=30)

jwt = JWTManager(app)


@jwt.expired_token_loader
def expired_token_callback(jwt_header, jwt_data):
    return jsonify({"error": "unauthorized"}), 401


@jwt.invalid_token_loader
def invalid_token_callback(error_string):
    return jsonify({"error": "unauthorized"}), 401


@jwt.unauthorized_loader
def unauthorized_callback(error_string):
    return jsonify({"error": "unauthorized"}), 401


@jwt.revoked_token_loader
def revoked_token_callback(jwt_header, jwt_data):
    return jsonify({"error": "unauthorized"}), 401


from auth import auth_bp  # noqa: E402
from gateway import gateway_bp  # noqa: E402

app.register_blueprint(auth_bp)
app.register_blueprint(gateway_bp)

PORT = int(os.environ.get("CORE_PORT", 2100))


@app.before_request
def check_jwt():
    if (
        request.path.startswith("/api/")
        and not request.path.startswith("/api/auth/")
        and request.path != "/api/health"
    ):
        verify_jwt_in_request()


@app.route("/api/health")
def health():
    return jsonify({"status": "ok"})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=PORT)
