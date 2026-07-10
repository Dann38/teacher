import base64
import json
import os
from datetime import datetime, timezone

from flask import jsonify, request

from database import db
from file_api import file_bp
from file_api.helpers import (
    MAX_FILE_SIZE,
    MAX_FILES,
    VALID_CATEGORIES,
    _compute_checksum,
    _file_to_dict,
    _save_file,
    _upload_root,
    _validate_mime,
)
from models import FileVersion, StoredFile


def _parse_multipart_files():
    raw = request.files.getlist("files")
    items = []
    for f in raw:
        if f.filename:
            items.append({
                "name": f.filename,
                "data": f,
                "mime_type": f.mimetype or "application/octet-stream",
            })
    try:
        ctx = json.loads(request.form.get("context", "{}"))
    except (json.JSONDecodeError, TypeError):
        ctx = {}
    cat = request.form.get("category", "")
    gk = request.form.get("group_key", "")
    return items, cat, gk, ctx


def _parse_json_files():
    body = request.get_json(silent=True) or {}
    items = body.get("files", [])
    ctx = body.get("context", {})
    cat = body.get("category", "")
    gk = body.get("group_key", "")
    return items, cat, gk, ctx


def _resolve_file_data(item):
    name = item.get("name", "unnamed")
    data = item.get("data")
    mime_type = item.get("mime_type", "application/octet-stream")
    if hasattr(data, "read"):
        data.seek(0, os.SEEK_END)
        size = data.tell()
        data.seek(0)
    elif isinstance(data, str):
        data = base64.b64decode(data)
        size = len(data)
        item["data"] = data
    elif isinstance(data, bytes):
        size = len(data)
    else:
        return None, None, None, None, (jsonify({"error": "Invalid file data"}), 400)
    return name, data, mime_type, size, None


def _upsert_file(name, data, mime_type, size, rel_path, checksum, category, group_key, context):
    existing = None
    if group_key:
        existing = StoredFile.query.filter_by(
            group_key=group_key, deleted_at=None
        ).first()
    if existing:
        db.session.add(FileVersion(
            file_id=existing.id, version=existing.version,
            name=existing.name, storage_path=existing.storage_path,
            size=existing.size, checksum=existing.checksum,
        ))
        existing.name = name
        existing.storage_path = rel_path
        existing.size = size
        existing.mime_type = mime_type
        existing.checksum = checksum
        existing.version += 1
        existing.context = context
        existing.updated_at = datetime.now(timezone.utc)
        return existing
    record = StoredFile(
        name=name, storage_path=rel_path, mime_type=mime_type,
        size=size, category=category or None, group_key=group_key or None,
        context=context or None, checksum=checksum,
    )
    db.session.add(record)
    return record


def _process_file_item(item, category, group_key, context):
    name, data, mime_type, size, err = _resolve_file_data(item)
    if err:
        return None, err[0], err[1]
    if not _validate_mime(mime_type):
        return None, jsonify({"error": f"Invalid MIME type: {mime_type}"}), 400
    if size > MAX_FILE_SIZE:
        return None, jsonify({"error": f"File too large: {name}"}), 413
    rel_path = _save_file(data, name, category or None)
    checksum = _compute_checksum(os.path.join(_upload_root(), rel_path))
    record = _upsert_file(name, data, mime_type, size, rel_path, checksum, category, group_key, context)
    db.session.flush()
    return _file_to_dict(record), None, None


@file_bp.route("/files/upload", methods=["POST"])
def upload_files():
    if request.is_json:
        items, cat, gk, ctx = _parse_json_files()
    else:
        items, cat, gk, ctx = _parse_multipart_files()

    if not items:
        return jsonify({"error": "No files provided"}), 400
    if len(items) > MAX_FILES:
        return jsonify({"error": f"Too many files, max {MAX_FILES}"}), 400
    if cat and cat not in VALID_CATEGORIES:
        return jsonify({"error": f"Invalid category: {cat}"}), 400

    results = []
    for item in items:
        record_dict, error_response, error_code = _process_file_item(
            item, cat, gk, ctx
        )
        if error_response:
            return error_response, error_code
        results.append(record_dict)

    db.session.commit()
    return jsonify({"files": results, "total": len(results)}), 201
