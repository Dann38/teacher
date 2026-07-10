import base64
import hashlib
import os
import uuid

from flask import current_app, request, send_file

MAX_FILE_SIZE = 100 * 1024 * 1024
MAX_FILES = 50
MAX_VERSIONS = 100

MIME_WHITELIST = {
    "image/",
    "application/pdf",
    "application/zip",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/x-ipynb+json",
    "text/",
}

CATEGORIES = {
    "submission": "\u0420\u0430\u0431\u043e\u0442\u0430 \u0441\u0442\u0443\u0434\u0435\u043d\u0442\u0430",
    "material": "\u0423\u0447\u0435\u0431\u043d\u044b\u0439 \u043c\u0430\u0442\u0435\u0440\u0438\u0430\u043b",
    "temp": "\u0412\u0440\u0435\u043c\u0435\u043d\u043d\u044b\u0439",
}
VALID_CATEGORIES = set(CATEGORIES.keys())


def _upload_root():
    base = os.environ.get("STORAGE_UPLOAD_DIR", "uploads")
    if not os.path.isabs(base):
        base = os.path.join(current_app.root_path, base)
    return os.path.abspath(base)


def _compute_checksum(filepath):
    sha = hashlib.sha256()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            sha.update(chunk)
    return sha.hexdigest()


def _get_extension(filename):
    if not filename:
        return ""
    _, ext = os.path.splitext(filename)
    return ext.lower()


def _validate_mime(mime_type):
    for prefix in MIME_WHITELIST:
        if prefix.endswith("/") and mime_type.startswith(prefix):
            return True
        if mime_type == prefix:
            return True
    return False


def _file_to_dict(obj):
    return {
        "id": obj.id,
        "name": obj.name,
        "storage_path": obj.storage_path,
        "mime_type": obj.mime_type,
        "size": obj.size,
        "category": obj.category,
        "group_key": obj.group_key,
        "version": obj.version,
        "context": obj.context,
        "checksum": obj.checksum,
        "download_count": obj.download_count,
        "deleted_at": obj.deleted_at.isoformat() if obj.deleted_at else None,
        "created_at": obj.created_at.isoformat() if obj.created_at else None,
        "updated_at": obj.updated_at.isoformat() if obj.updated_at else None,
        "version_count": len(obj.versions) if obj.versions else 0,
        "download_url": f"/api/storage/files/{obj.id}/download",
    }


def _version_to_dict(obj):
    return {
        "id": obj.id,
        "file_id": obj.file_id,
        "version": obj.version,
        "name": obj.name,
        "storage_path": obj.storage_path,
        "size": obj.size,
        "checksum": obj.checksum,
        "created_at": obj.created_at.isoformat() if obj.created_at else None,
        "download_url": f"/api/storage/files/{obj.file_id}/versions/{obj.id}/download",
    }


def _save_file(file_data, filename, category):
    ext = _get_extension(filename)
    disk_name = f"{uuid.uuid4()}{ext}"
    target_dir = os.path.join(_upload_root(), category) if category else _upload_root()
    os.makedirs(target_dir, exist_ok=True)
    filepath = os.path.join(target_dir, disk_name)
    if hasattr(file_data, "save"):
        file_data.save(filepath)
    else:
        with open(filepath, "wb") as f:
            f.write(file_data)
    rel_path = os.path.join(category, disk_name) if category else disk_name
    return rel_path


def _send_file_response(filepath, filename, mime_type):
    size = os.path.getsize(filepath)
    range_header = request.headers.get("Range", "")
    if range_header.startswith("bytes="):
        range_spec = range_header[6:].split("-")
        start = int(range_spec[0]) if range_spec[0] else 0
        end = int(range_spec[1]) if len(range_spec) > 1 and range_spec[1] else size - 1
        length = end - start + 1
        with open(filepath, "rb") as f:
            f.seek(start)
            data = f.read(length)
        resp = current_app.response_class(
            data, 206, mimetype=mime_type, direct_passthrough=True
        )
        resp.headers["Content-Range"] = f"bytes {start}-{end}/{size}"
        resp.headers["Accept-Ranges"] = "bytes"
        resp.headers["Content-Length"] = str(length)
        resp.headers["Content-Disposition"] = f'attachment; filename="{filename}"'
        return resp
    return send_file(
        filepath,
        mimetype=mime_type,
        as_attachment=True,
        download_name=filename,
        conditional=True,
    )
