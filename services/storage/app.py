from flask import Flask, jsonify

from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.config.from_prefixed_env("STORAGE")
if not app.config.get("PORT"):
    app.config["PORT"] = 2103


@app.route("/api/storage/health")
def health():
    return jsonify({"status": "ok"})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=app.config["PORT"])
