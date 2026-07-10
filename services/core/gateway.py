import os

import requests
from flask import Blueprint, jsonify, request

gateway_bp = Blueprint("gateway", __name__)

_SERVICE_CONFIG = {
    "materials": {
        "host": os.environ.get("MATERIALS_HOST", "materials"),
        "port": int(os.environ.get("MATERIALS_PORT", 2101)),
    },
}

_HOP_HEADERS = {"host", "content-length", "connection", "transfer-encoding"}


def _filter_headers(headers):
    return {
        key: value
        for key, value in headers.items()
        if key.lower() not in _HOP_HEADERS
    }


def _proxy(service_name, path):
    config = _SERVICE_CONFIG.get(service_name)
    if not config:
        return jsonify({"error": "service_not_found", "service": service_name}), 404

    target_url = f"http://{config['host']}:{config['port']}/api/{service_name}"
    if path:
        target_url += f"/{path}"

    filtered_headers = _filter_headers(dict(request.headers))
    body = request.get_json(silent=True)

    try:
        upstream_resp = requests.request(
            method=request.method,
            url=target_url,
            params=request.args,
            headers=filtered_headers,
            json=body,
            timeout=30,
        )
    except requests.RequestException:
        return jsonify({"error": "service_unavailable", "service": service_name}), 502

    response_headers = [
        (key, value)
        for key, value in upstream_resp.headers.items()
        if key.lower() not in _HOP_HEADERS
    ]

    return (upstream_resp.content, upstream_resp.status_code, response_headers)


@gateway_bp.route("/api/materials/", defaults={"path": ""}, strict_slashes=False)
@gateway_bp.route("/api/materials/<path:path>")
def proxy_materials(path):
    return _proxy("materials", path)


@gateway_bp.route("/api/checker/", defaults={"path": ""})
@gateway_bp.route("/api/checker/<path:path>")
def proxy_checker(path):
    return jsonify({"error": "service_unavailable", "service": "checker"}), 503


@gateway_bp.route("/api/grades/", defaults={"path": ""})
@gateway_bp.route("/api/grades/<path:path>")
def proxy_grades(path):
    return jsonify({"error": "service_unavailable", "service": "grades"}), 503
