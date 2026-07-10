import os
from datetime import datetime, timezone

from flask import jsonify, request
from sqlalchemy import func

from database import db
from file_api import file_bp
from file_api.helpers import _file_to_dict, _send_file_response, _upload_root
from models import StoredFile


def _build_files_query():
    q = StoredFile.query.filter(StoredFile.deleted_at.is_(None))
    search = request.args.get("q", "").strip()
    if search:
        q = q.filter(StoredFile.name.ilike(f"%{search}%"))
    category = request.args.get("category", "").strip()
    if category:
        q = q.filter(StoredFile.category == category)
    group_key = request.args.get("group_key", "").strip()
    if group_key:
        q = q.filter(StoredFile.group_key == group_key)
    mime_type = request.args.get("mime_type", "").strip()
    if mime_type:
        q = q.filter(StoredFile.mime_type.ilike(f"%{mime_type}%"))
    assessment_id = request.args.get("context.assessment_id", "").strip()
    if assessment_id:
        q = q.filter(
            func.json_extract(StoredFile.context, "$.assessment_id") == int(assessment_id)
        )
    return q


def _apply_sort_and_paginate(query):
    sort_param = request.args.get("sort", "-created_at").strip()
    desc = sort_param.startswith("-")
    field_name = sort_param.lstrip("-")
    sort_col = getattr(StoredFile, field_name, None)
    if sort_col:
        query = query.order_by(sort_col.desc() if desc else sort_col.asc())
    else:
        query = query.order_by(StoredFile.created_at.desc())
    page = request.args.get("page", 1, type=int)
    per_page = min(request.args.get("per_page", 20, type=int), 50)
    return query.paginate(page=page, per_page=per_page, error_out=False)


@file_bp.route("/files", methods=["GET"])
def list_files():
    q = _build_files_query()
    pagination = _apply_sort_and_paginate(q)
    return jsonify({
        "items": [_file_to_dict(i) for i in pagination.items],
        "total": pagination.total,
        "page": pagination.page,
        "per_page": pagination.per_page,
    })


@file_bp.route("/files/<id>", methods=["GET"])
def get_file(id):
    f = db.session.get(StoredFile, id)
    if not f:
        return jsonify({"error": "File not found"}), 404
    return jsonify(_file_to_dict(f))


@file_bp.route("/files/<id>/download", methods=["GET"])
def download_file(id):
    f = db.session.get(StoredFile, id)
    if not f:
        return jsonify({"error": "File not found"}), 404
    if f.deleted_at:
        return jsonify({"error": "File has been deleted"}), 410
    f.download_count += 1
    db.session.commit()
    abs_path = os.path.join(_upload_root(), f.storage_path)
    return _send_file_response(abs_path, f.name, f.mime_type)


@file_bp.route("/files/<id>", methods=["DELETE"])
def delete_file(id):
    f = db.session.get(StoredFile, id)
    if not f:
        return jsonify({"error": "File not found"}), 404
    f.deleted_at = datetime.now(timezone.utc)
    db.session.commit()
    return jsonify({"deleted": True, "id": f.id})
