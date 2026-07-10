from flask import jsonify

from file_api import file_bp
from file_api.helpers import CATEGORIES
from models import FileVersion, StoredFile


@file_bp.route("/categories", methods=["GET"])
def get_categories():
    items = []
    for code, label in CATEGORIES.items():
        file_count = StoredFile.query.filter_by(
            category=code, deleted_at=None
        ).count()
        items.append({"code": code, "label": label, "file_count": file_count})
    return jsonify({"items": items})


@file_bp.route("/stats", methods=["GET"])
def get_stats():
    active = StoredFile.query.filter(StoredFile.deleted_at.is_(None)).all()
    total_size = sum(f.size for f in active)

    by_category = {}
    for code in CATEGORIES:
        cat_files = [f for f in active if f.category == code]
        by_category[code] = {
            "count": len(cat_files),
            "size": sum(f.size for f in cat_files),
        }

    return jsonify({
        "total_files": len(active),
        "total_size": total_size,
        "by_category": by_category,
        "total_versions": FileVersion.query.count(),
        "deleted_files": StoredFile.query.filter(
            StoredFile.deleted_at.isnot(None)
        ).count(),
    })
