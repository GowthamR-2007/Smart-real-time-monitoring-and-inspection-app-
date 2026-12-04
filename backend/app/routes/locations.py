"""Location and Asset management REST API routes."""

from flask import Blueprint, jsonify, request
from app.auth.decorators import role_required
from app.extensions import db
from app.models import Asset, Inspection, Issue, Location

locations_bp = Blueprint("locations", __name__, url_prefix="/api")


@locations_bp.get("/locations")
@role_required("ADMIN", "INSPECTOR", "VIEWER")
def list_locations():
    include_assets = request.args.get("include_assets", "true").lower() == "true"
    status = request.args.get("status")
    search = (request.args.get("search") or "").strip()

    query = Location.query
    if status:
        query = query.filter(Location.status == status)
    if search:
        query = query.filter(
            (Location.name.ilike(f"%{search}%"))
            | (Location.code.ilike(f"%{search}%"))
            | (Location.address.ilike(f"%{search}%"))
        )
    locs = query.order_by(Location.id.asc()).all()
    return (
        jsonify({"locations": [loc.to_dict(include_assets=include_assets) for loc in locs]}),
        200,
    )


@locations_bp.get("/locations/<int:location_id>")
@role_required("ADMIN", "INSPECTOR", "VIEWER")
def get_location(location_id: int):
    loc = db.session.get(Location, location_id)
    if not loc:
        return jsonify({"error": "Location not found"}), 404
    return jsonify({"location": loc.to_dict(include_assets=True)}), 200


@locations_bp.post("/locations")
@role_required("ADMIN")
def create_location():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    code = (data.get("code") or "").strip().upper()
    address = (data.get("address") or "").strip()
    if not name or not code or not address:
        return jsonify({"error": "Name, code, and address are required"}), 400

    if Location.query.filter_by(code=code).first():
        return jsonify({"error": f"Location code '{code}' already exists"}), 409

    loc = Location(
        name=name,
        code=code,
        address=address,
        facility_type=(data.get("facility_type") or "Facility").strip(),
        latitude=float(data["latitude"]) if data.get("latitude") not in (None, "") else None,
        longitude=float(data["longitude"]) if data.get("longitude") not in (None, "") else None,
        status=(data.get("status") or "Active").strip(),
        description=(data.get("description") or "").strip() or None,
    )
    db.session.add(loc)
    db.session.commit()
    return jsonify({"location": loc.to_dict(include_assets=True)}), 201


@locations_bp.put("/locations/<int:location_id>")
@role_required("ADMIN")
def update_location(location_id: int):
    loc = db.session.get(Location, location_id)
    if not loc:
        return jsonify({"error": "Location not found"}), 404
    data = request.get_json(silent=True) or {}

    if "code" in data and data["code"].strip():
        new_code = data["code"].strip().upper()
        existing = Location.query.filter(
            Location.code == new_code, Location.id != location_id
        ).first()
        if existing:
            return jsonify({"error": f"Location code '{new_code}' already in use"}), 409
        loc.code = new_code

    for field in ("name", "address", "facility_type", "status", "description"):
        if field in data and data[field] is not None:
            setattr(loc, field, str(data[field]).strip())

    if "latitude" in data:
        loc.latitude = float(data["latitude"]) if data["latitude"] not in (None, "") else None
    if "longitude" in data:
        loc.longitude = float(data["longitude"]) if data["longitude"] not in (None, "") else None

    db.session.commit()
    return jsonify({"location": loc.to_dict(include_assets=True)}), 200


@locations_bp.delete("/locations/<int:location_id>")
@role_required("ADMIN")
def delete_location(location_id: int):
    loc = db.session.get(Location, location_id)
    if not loc:
        return jsonify({"error": "Location not found"}), 404

    has_inspections = Inspection.query.filter_by(location_id=location_id).first() is not None
    has_issues = Issue.query.filter_by(location_id=location_id).first() is not None
    if has_inspections or has_issues:
        return (
            jsonify(
                {
                    "error": "Cannot delete location with existing inspection or issue records. Set status to Inactive instead."
                }
            ),
            409,
        )

    db.session.delete(loc)
    db.session.commit()
    return jsonify({"message": "Location deleted"}), 200


@locations_bp.get("/assets")
@role_required("ADMIN", "INSPECTOR", "VIEWER")
def list_assets():
    location_id = request.args.get("location_id", type=int)
    query = Asset.query
    if location_id:
        query = query.filter_by(location_id=location_id)
    assets = query.order_by(Asset.id.asc()).all()
    return jsonify({"assets": [a.to_dict() for a in assets]}), 200


@locations_bp.post("/assets")
@role_required("ADMIN")
def create_asset():
    data = request.get_json(silent=True) or {}
    location_id = data.get("location_id")
    name = (data.get("name") or "").strip()
    asset_tag = (data.get("asset_tag") or "").strip().upper()
    if not location_id or not name or not asset_tag:
        return jsonify({"error": "location_id, name, and asset_tag are required"}), 400

    if not db.session.get(Location, int(location_id)):
        return jsonify({"error": "Location not found"}), 404
    if Asset.query.filter_by(asset_tag=asset_tag).first():
        return jsonify({"error": f"Asset tag '{asset_tag}' already exists"}), 409

    asset = Asset(
        location_id=int(location_id),
        name=name,
        asset_tag=asset_tag,
        category=(data.get("category") or "Equipment").strip(),
        model_number=(data.get("model_number") or "").strip() or None,
        status=(data.get("status") or "Operational").strip(),
        has_pressure_sensor=bool(data.get("has_pressure_sensor", True)),
        is_active=bool(data.get("is_active", True)),
    )
    db.session.add(asset)
    db.session.commit()
    return jsonify({"asset": asset.to_dict()}), 201


@locations_bp.put("/assets/<int:asset_id>")
@role_required("ADMIN")
def update_asset(asset_id: int):
    asset = db.session.get(Asset, asset_id)
    if not asset:
        return jsonify({"error": "Asset not found"}), 404
    data = request.get_json(silent=True) or {}
    for field in ("name", "category", "model_number", "status"):
        if field in data and data[field] is not None:
            setattr(asset, field, str(data[field]).strip())
    if "has_pressure_sensor" in data:
        asset.has_pressure_sensor = bool(data["has_pressure_sensor"])
    if "is_active" in data:
        asset.is_active = bool(data["is_active"])
    if "location_id" in data and data["location_id"]:
        if not db.session.get(Location, int(data["location_id"])):
            return jsonify({"error": "Target location not found"}), 404
        asset.location_id = int(data["location_id"])
    db.session.commit()
    return jsonify({"asset": asset.to_dict()}), 200


@locations_bp.delete("/assets/<int:asset_id>")
@role_required("ADMIN")
def delete_asset(asset_id: int):
    asset = db.session.get(Asset, asset_id)
    if not asset:
        return jsonify({"error": "Asset not found"}), 404
    db.session.delete(asset)
    db.session.commit()
    return jsonify({"message": "Asset deleted"}), 200
