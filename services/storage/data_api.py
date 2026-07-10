from flask import Blueprint, jsonify, request
from sqlalchemy import exc as sa_exc, func as sa_func

from database import db
from models import Block, Draft, Material, Template, Topic, User

data_bp = Blueprint("data", __name__, url_prefix="/api/storage/data")

_ENTITY_MAP = {
    "users": User, "templates": Template, "topics": Topic,
    "materials": Material, "blocks": Block, "drafts": Draft,
}

_REQUIRED = {
    User: ["username", "password_hash"],
    Template: ["name", "material_type", "css"],
    Topic: ["name"],
    Material: ["title", "type"],
    Block: ["material_id", "type", "content"],
    Draft: ["material_id", "content"],
}

_READONLY = {"id", "created_at", "updated_at"}

_SEARCHABLE = {
    User: ["username"], Template: ["name", "description"],
    Topic: ["name", "description"], Material: ["title", "description"],
    Block: ["content"], Draft: ["content"],
}

def _get_model(entity_name):
    return _ENTITY_MAP.get(entity_name)

def _model_to_dict(instance, include_hash=False):
    result = {}
    for col in instance.__table__.columns:
        if col.key == "password_hash" and not include_hash:
            continue
        result[col.key] = getattr(instance, col.key)
    return result

def _apply_query_params(query, model, args):
    args = dict(args)
    search = args.pop("q", None)
    page = max(1, int(args.pop("page", 1)))
    per_page = min(max(1, int(args.pop("per_page", 20))), 100)
    sort_param = args.pop("sort", "-id")
    if search:
        fields = _SEARCHABLE.get(model, [])
        if fields:
            filters = [getattr(model, f).ilike(f"%{search}%") for f in fields]
            query = query.filter(sa_func.or_(*filters))
    for key, value in args.items():
        if hasattr(model, key):
            query = query.filter(getattr(model, key) == value)
    desc = sort_param.startswith("-")
    field_name = sort_param.lstrip("-")
    if hasattr(model, field_name):
        col = getattr(model, field_name)
        query = query.order_by(col.desc() if desc else col.asc())
    return query.paginate(page=page, per_page=per_page, error_out=False)

def _validate_fields(model, data, is_update=False):
    required = _REQUIRED.get(model, [])
    errors = []
    if not is_update:
        for field in required:
            if field not in data or data[field] is None:
                errors.append(f"'{field}' is required")
    for key, value in data.items():
        if key in _READONLY:
            errors.append(f"'{key}' is read-only")
        elif not hasattr(model, key):
            errors.append(f"unknown field '{key}'")
        elif value is not None:
            col = model.__table__.columns[key]
            expected = col.type.python_type
            if expected is str and not isinstance(value, str):
                errors.append(f"'{key}' must be a string")
            elif expected is int and not isinstance(value, int):
                errors.append(f"'{key}' must be an integer")
    return errors

def _handle_list(entity):
    model = _get_model(entity)
    if not model:
        return jsonify({"error": f"unknown entity: {entity}"}), 404
    if entity == "topics" and request.args.get("flat", "true") == "false":
        topics = model.query.order_by(model.id).all()
        topic_map, roots = {}, []
        for t in topics:
            d = _model_to_dict(t)
            d["children"] = []
            topic_map[t.id] = d
        for t in topics:
            if t.parent_id and t.parent_id in topic_map:
                topic_map[t.parent_id]["children"].append(topic_map[t.id])
            else:
                roots.append(topic_map[t.id])
        return jsonify({"items": roots})
    pagination = _apply_query_params(model.query, model, request.args)
    if entity == "users" and request.args.get("with_password") == "1":
        return jsonify({"items": [_model_to_dict(i, include_hash=True) for i in pagination.items], "total": pagination.total, "page": pagination.page, "per_page": pagination.per_page})
    return jsonify({"items": [_model_to_dict(i) for i in pagination.items], "total": pagination.total, "page": pagination.page, "per_page": pagination.per_page})

def _handle_create(entity):
    model = _get_model(entity)
    if not model:
        return jsonify({"error": f"unknown entity: {entity}"}), 404
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "request body must be JSON"}), 400
    errors = _validate_fields(model, data)
    if errors:
        return jsonify({"error": "; ".join(errors)}), 400
    try:
        instance = model(**data)
        db.session.add(instance)
        db.session.commit()
        return jsonify(_model_to_dict(instance)), 201
    except sa_exc.IntegrityError:
        db.session.rollback()
        return jsonify({"error": "unique constraint violation"}), 409

def _handle_get(entity, id):
    model = _get_model(entity)
    if not model:
        return jsonify({"error": f"unknown entity: {entity}"}), 404
    instance = model.query.get(id)
    if not instance:
        return jsonify({"error": f"{entity} {id} not found"}), 404
    return jsonify(_model_to_dict(instance))

def _handle_update(entity, id):
    model = _get_model(entity)
    if not model:
        return jsonify({"error": f"unknown entity: {entity}"}), 404
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "request body must be JSON"}), 400
    instance = model.query.get(id)
    if not instance:
        return jsonify({"error": f"{entity} {id} not found"}), 404
    errors = _validate_fields(model, data, is_update=True)
    if errors:
        return jsonify({"error": "; ".join(errors)}), 400
    try:
        for key, value in data.items():
            if key not in _READONLY and hasattr(model, key):
                setattr(instance, key, value)
        db.session.commit()
        return jsonify(_model_to_dict(instance))
    except sa_exc.IntegrityError:
        db.session.rollback()
        return jsonify({"error": "unique constraint violation"}), 409

def _handle_delete(entity, id):
    model = _get_model(entity)
    if not model:
        return jsonify({"error": f"unknown entity: {entity}"}), 404
    instance = model.query.get(id)
    if not instance:
        return jsonify({"error": f"{entity} {id} not found"}), 404
    try:
        db.session.delete(instance)
        db.session.commit()
        return jsonify({"deleted": True})
    except sa_exc.IntegrityError:
        db.session.rollback()
        return jsonify({"error": "cannot delete: referenced by other records"}), 400

def _handle_reorder(mid):
    material = Material.query.get(mid)
    if not material:
        return jsonify({"error": f"material {mid} not found"}), 404
    data = request.get_json(silent=True)
    if not data or "order" not in data:
        return jsonify({"error": "'order' field is required"}), 400
    order = data["order"]
    if not isinstance(order, list) or not all(isinstance(i, int) for i in order):
        return jsonify({"error": "'order' must be a list of integers"}), 400
    block_ids = {b.id for b in Block.query.filter_by(material_id=mid).all()}
    if set(order) != block_ids:
        return jsonify({"error": "order must contain exactly all block IDs of this material"}), 400
    for idx, block_id in enumerate(order):
        Block.query.filter_by(id=block_id, material_id=mid).update({"sort_order": -(idx + 1)})
    db.session.flush()
    for idx, block_id in enumerate(order):
        Block.query.filter_by(id=block_id, material_id=mid).update({"sort_order": idx})
    db.session.commit()
    return jsonify({"reordered": True})

for entity in _ENTITY_MAP:
    data_bp.add_url_rule(f"/{entity}", f"list_{entity}", _handle_list, methods=["GET"], defaults={"entity": entity})
    data_bp.add_url_rule(f"/{entity}", f"create_{entity}", _handle_create, methods=["POST"], defaults={"entity": entity})
    data_bp.add_url_rule(f"/{entity}/<int:id>", f"get_{entity}", _handle_get, methods=["GET"], defaults={"entity": entity})
    data_bp.add_url_rule(f"/{entity}/<int:id>", f"update_{entity}", _handle_update, methods=["PUT"], defaults={"entity": entity})
    data_bp.add_url_rule(f"/{entity}/<int:id>", f"delete_{entity}", _handle_delete, methods=["DELETE"], defaults={"entity": entity})

data_bp.add_url_rule("/materials/<int:mid>/blocks/reorder", "reorder_blocks", _handle_reorder, methods=["PUT"])
