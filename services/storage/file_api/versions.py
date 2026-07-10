import os
from datetime import datetime, timezone

from flask import jsonify, request

from database import db
from file_api import file_bp
from file_api.helpers import (
    MAX_FILE_SIZE,
    MAX_VERSIONS,
    _compute_checksum,
    _file_to_dict,
    _save_file,
    _send_file_response,
    _upload_root,
    _validate_mime,
    _version_to_dict,
)
from models import FileVersion, StoredFile


@file_bp.route("/files/<id>/versions", methods=["GET"])
def list_versions(id):
    f = db.session.get(StoredFile, id)
    if not f:
        return jsonify({"error": "File not found"}), 404
    versions = (
        FileVersion.query
        .filter_by(file_id=id)
        .order_by(FileVersion.created_at.desc())
        .all()
    )
    return jsonify({
        "items": [_version_to_dict(v) for v in versions],
        "total": len(versions),
    })


def _parse_version_multipart():
    file = request.files.get("file")
    if not file or not file.filename:
        return None, None, None, None
    name = request.form.get("name", file.filename)
    mime_type = file.mimetype or "application/octet-stream"
    file.seek(0, os.SEEK_END)
    size = file.tell()
    file.seek(0)
    return file, name, mime_type, size


def _parse_version_json(stored_file):
    body = request.get_json(silent=True) or {}
    raw = body.get("data")
    if not raw:
        return None, None, None, None
    import base64
    file_data = base64.b64decode(raw)
    name = body.get("name", stored_file.name)
    mime_type = body.get("mime_type", stored_file.mime_type)
    size = len(file_data)
    return file_data, name, mime_type, size


def _resolve_version_data(stored_file):
    if request.is_json:
        return _parse_version_json(stored_file)
    return _parse_version_multipart()


def _validate_version_data(file_data, mime_type, size):
    if file_data is None:
        return jsonify({"error": "No file provided"}), 400
    if not _validate_mime(mime_type):
        return jsonify({"error": f"Invalid MIME type: {mime_type}"}), 400
    if size > MAX_FILE_SIZE:
        return jsonify({"error": "File too large"}), 413
    return None


@file_bp.route("/files/<id>/versions", methods=["POST"])
def upload_version(id):
    f = db.session.get(StoredFile, id)
    if not f:
        return jsonify({"error": "File not found"}), 404
    version_count = FileVersion.query.filter_by(file_id=id).count()
    if version_count >= MAX_VERSIONS:
        return jsonify({"error": f"Max versions ({MAX_VERSIONS}) reached"}), 400
    file_data, name, mime_type, size = _resolve_version_data(f)
    err = _validate_version_data(file_data, mime_type, size)
    if err:
        return err
    old_version = f.version
    db.session.add(FileVersion(
        file_id=f.id, version=old_version, name=f.name,
        storage_path=f.storage_path, size=f.size, checksum=f.checksum,
    ))
    rel_path = _save_file(file_data, name, f.category or None)
    f.name = name
    f.storage_path = rel_path
    f.size = size
    f.mime_type = mime_type
    f.checksum = _compute_checksum(os.path.join(_upload_root(), rel_path))
    f.version = old_version + 1
    f.updated_at = datetime.now(timezone.utc)
    db.session.commit()
    return jsonify(_file_to_dict(f)), 201


@file_bp.route("/files/<id>/versions/<vid>", methods=["GET"])
def get_version(id, vid):
    v = db.session.get(FileVersion, vid)
    if not v or v.file_id != id:
        return jsonify({"error": "Version not found"}), 404
    return jsonify(_version_to_dict(v))


@file_bp.route("/files/<id>/versions/<vid>/download", methods=["GET"])
def download_version(id, vid):
    v = db.session.get(FileVersion, vid)
    if not v or v.file_id != id:
        return jsonify({"error": "Version not found"}), 404
    parent = db.session.get(StoredFile, id)
    mime_type = parent.mime_type if parent else "application/octet-stream"
    abs_path = os.path.join(_upload_root(), v.storage_path)
    return _send_file_response(abs_path, v.name, mime_type)
