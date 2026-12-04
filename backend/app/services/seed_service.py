"""Idempotent database seed service for roles, demo users, locations, assets, templates, inspections, issues, and alerts."""

from datetime import date, datetime, timedelta, timezone
from app.extensions import db
from app.models import (
    Alert,
    Asset,
    Inspection,
    InspectionChecklistItem,
    InspectionResult,
    InspectionTemplate,
    Issue,
    IssueHistory,
    Location,
    MonitoringReading,
    MonitoringThreshold,
    Notification,
    Role,
    SystemSetting,
    User,
)


def seed_database():
    """Populate initial roles and realistic demonstration data if empty."""
    # 1. Roles
    role_specs = [
        ("ADMIN", "Full administrative access across users, locations, inspections, alerts, and settings."),
        ("INSPECTOR", "Field inspector access to execute assigned inspections and report/update issues."),
        ("VIEWER", "Read-only stakeholder access to monitoring dashboards, inspection history, and reports."),
    ]
    roles = {}
    for name, desc in role_specs:
        role = Role.query.filter_by(name=name).first()
        if not role:
            role = Role(name=name, description=desc)
            db.session.add(role)
            db.session.flush()
        roles[name] = role

    # 2. System Settings
    default_settings = [
        ("simulator_enabled", "true", "Enable DEMO/SIMULATED sensor generator when IoT hardware is absent"),
        ("simulator_interval_seconds", "5", "Interval in seconds between simulated telemetry cycles"),
        ("allow_public_registration", "true", "Allow public registration (restricted to VIEWER role)"),
    ]
    for key, val, desc in default_settings:
        if not SystemSetting.query.filter_by(key=key).first():
            db.session.add(SystemSetting(key=key, value=val, description=desc))

    # 3. Demo Users
    demo_users_spec = [
        ("admin@smartmonitor.io", "admin", "Elena Vance", "Admin@123", "ADMIN", "Operations HQ", "+1-555-0101"),
        ("inspector1@smartmonitor.io", "inspector1", "Marcus Cole", "Inspector@123", "INSPECTOR", "Field Engineering", "+1-555-0102"),
        ("inspector2@smartmonitor.io", "inspector2", "Priya Nair", "Inspector@123", "INSPECTOR", "Safety & QA", "+1-555-0103"),
        ("viewer@smartmonitor.io", "viewer", "David Kim", "Viewer@123", "VIEWER", "Compliance Audit", "+1-555-0104"),
    ]
    users = {}
    for email, username, full_name, raw_pw, role_name, dept, phone in demo_users_spec:
        u = User.query.filter_by(email=email).first()
        if not u:
            u = User(
                email=email,
                username=username,
                full_name=full_name,
                role_id=roles[role_name].id,
                department=dept,
                phone=phone,
                is_active=True,
            )
            u.set_password(raw_pw)
            db.session.add(u)
            db.session.flush()
        users[username] = u

    # Skip operational demo seed if locations already exist
    if Location.query.count() > 0:
        db.session.commit()
        return

    # 4. Locations & Coordinates (Leaflet map ready)
    loc_specs = [
        ("North Cold Storage Plant", "LOC-NCP-01", "140 Industrial Pkwy, Detroit, MI", "Cold Storage", 42.3314, -83.0458, "Active", "Primary refrigerated logistics hub with automated HVAC and ammonia chillers."),
        ("East Substation & Power Grid", "LOC-ESP-02", "820 Gridline Ave, Columbus, OH", "Power Substation", 39.9612, -82.9988, "Active", "High-voltage switchgear, backup diesel generators, and transformer bays."),
        ("Central Cleanroom Lab", "LOC-CCL-03", "50 Innovation Blvd, Pittsburgh, PA", "Manufacturing Lab", 40.4406, -79.9959, "Active", "ISO-7 cleanroom production floor requiring strict humidity and pressure control."),
        ("West Chemical Warehouse", "LOC-WCW-04", "310 Harbor Rd, Cleveland, OH", "Chemical Storage", 41.4993, -81.6944, "Maintenance", "Hazardous materials containment bays with ventilation scrubbers."),
    ]
    locations = []
    for name, code, addr, ftype, lat, lng, status, desc in loc_specs:
        loc = Location(
            name=name,
            code=code,
            address=addr,
            facility_type=ftype,
            latitude=lat,
            longitude=lng,
            status=status,
            description=desc,
        )
        db.session.add(loc)
        db.session.flush()
        locations.append(loc)

    # 5. Assets
    asset_specs = [
        (locations[0], "Cryo Chiller Unit A1", "AST-CH-101", "HVAC / Chiller", "ThermoKing-X9", "Operational", True),
        (locations[0], "Cold Bay Condenser B2", "AST-CD-102", "Refrigeration", "Carrier-420", "Warning", True),
        (locations[1], "Main Step-Down Transformer", "AST-TR-201", "Electrical", "ABB-T750", "Operational", False),
        (locations[1], "Backup Generator G1", "AST-GN-202", "Power Backup", "CAT-C18", "Operational", True),
        (locations[2], "HEPA Air Handler AH-01", "AST-AH-301", "Air Handling", "CleanAir-900", "Operational", True),
        (locations[3], "Scrubber Exhaust Fan EF-4", "AST-EF-401", "Ventilation", "EnviroFan-60", "Critical", True),
    ]
    assets = []
    for loc, name, tag, cat, model, status, has_p in asset_specs:
        a = Asset(
            location_id=loc.id,
            name=name,
            asset_tag=tag,
            category=cat,
            model_number=model,
            status=status,
            has_pressure_sensor=has_p,
            is_active=True,
        )
        db.session.add(a)
        db.session.flush()
        assets.append(a)

    # 6. Global & Asset-specific Thresholds
    db.session.add(
        MonitoringThreshold(
            asset_id=None,
            temp_min=10.0,
            temp_max=34.0,
            temp_critical_max=40.0,
            humidity_min=20.0,
            humidity_max=72.0,
            humidity_critical_max=84.0,
            pressure_min=95.0,
            pressure_max=110.0,
            pressure_critical_max=118.0,
            is_active=True,
        )
    )
    # Tighter threshold for Cold Storage Chiller
    db.session.add(
        MonitoringThreshold(
            asset_id=assets[0].id,
            temp_min=-5.0,
            temp_max=28.0,
            temp_critical_max=35.0,
            humidity_min=25.0,
            humidity_max=68.0,
            humidity_critical_max=80.0,
            pressure_min=96.0,
            pressure_max=108.0,
            pressure_critical_max=115.0,
            is_active=True,
        )
    )

    # 7. Historical Simulated Readings
    now = datetime.now(timezone.utc)
    for idx, asset in enumerate(assets):
        for step in range(12, 0, -1):
            t_val = 21.5 + (idx * 1.4) + (0.6 if step % 2 == 0 else -0.4)
            h_val = 45.0 + (idx * 2.5)
            p_val = 101.2 + (idx * 0.5) if asset.has_pressure_sensor else None
            op = "Normal"
            al = "Clear"
            if asset.status == "Critical" and step == 1:
                t_val = 42.8
                h_val = 85.4
                op = "Critical"
                al = "Critical"
            elif asset.status == "Warning" and step == 1:
                t_val = 35.4
                op = "Warning"
                al = "Warning"
            db.session.add(
                MonitoringReading(
                    asset_id=asset.id,
                    temperature=t_val,
                    humidity=h_val,
                    pressure=p_val,
                    operational_status=op,
                    alert_status=al,
                    source_type="SIMULATED",
                    is_simulated=True,
                    recorded_at=now - timedelta(minutes=step * 5),
                )
            )

    # 8. Inspection Templates & Checklist Items
    t1 = InspectionTemplate(
        name="HVAC & Thermal Safety Checklist",
        category="Environmental & HVAC",
        description="Standard thermal, pressure gauge, and leak verification checklist.",
        created_by=users["admin"].id,
    )
    t2 = InspectionTemplate(
        name="Electrical Substation Safety Audit",
        category="Electrical Safety",
        description="High-voltage switchgear, grounding, and fire suppression inspection.",
        created_by=users["admin"].id,
    )
    db.session.add_all([t1, t2])
    db.session.flush()

    t1_items = [
        InspectionChecklistItem(template_id=t1.id, item_order=1, title="Verify intake air filter cleanliness", description="Inspect filters for blockage or particulate buildup."),
        InspectionChecklistItem(template_id=t1.id, item_order=2, title="Check coolant pressure gauge within safe band", description="Confirm gauge matches digital sensor within 2%."),
        InspectionChecklistItem(template_id=t1.id, item_order=3, title="Inspect seals, gaskets, and condensate drain", description="Look for moisture pooling or frost cracks."),
        InspectionChecklistItem(template_id=t1.id, item_order=4, title="Test emergency thermal cutoff switch", description="Confirm manual trip & reset responsiveness."),
    ]
    t2_items = [
        InspectionChecklistItem(template_id=t2.id, item_order=1, title="Verify switchgear thermal imaging baseline", description="Check busbars for hotspots exceeding 60°C."),
        InspectionChecklistItem(template_id=t2.id, item_order=2, title="Inspect protective grounding straps", description="Ensure zero corrosion and tight torque bolts."),
        InspectionChecklistItem(template_id=t2.id, item_order=3, title="Confirm fire suppression cylinder charge", description="Verify pressure needle is in green zone."),
    ]
    db.session.add_all(t1_items + t2_items)
    db.session.flush()

    # 9. Inspections (Completed, In Progress, Scheduled, Overdue)
    today = date.today()
    insp_specs = [
        ("INSP-2026-0001", "Weekly Chiller Thermal Audit", locations[0], assets[0], t1, users["inspector1"], today - timedelta(days=5), "High", "Completed", t1_items, ["Pass", "Pass", "Pass", "Pass"]),
        ("INSP-2026-0002", "Condenser Coil & Drain Inspection", locations[0], assets[1], t1, users["inspector2"], today - timedelta(days=2), "Critical", "Completed", t1_items, ["Pass", "Fail", "Pass", "Not Applicable"]),
        ("INSP-2026-0003", "Substation Switchgear Safety Check", locations[1], assets[2], t2, users["inspector1"], today, "High", "In Progress", t2_items, ["Pass", None, None]),
        ("INSP-2026-0004", "Cleanroom HEPA Airflow Verification", locations[2], assets[4], t1, users["inspector2"], today + timedelta(days=2), "Medium", "Scheduled", t1_items, [None, None, None, None]),
        ("INSP-2026-0005", "Scrubber Exhaust Emergency Audit", locations[3], assets[5], t1, users["inspector1"], today - timedelta(days=1), "Critical", "Overdue", t1_items, [None, None, None, None]),
    ]

    created_inspections = []
    for code, title, loc, asset, tmpl, insp_user, sdate, prio, st, items, res_vals in insp_specs:
        insp = Inspection(
            inspection_code=code,
            title=title,
            location_id=loc.id,
            asset_id=asset.id,
            template_id=tmpl.id,
            inspector_id=insp_user.id,
            created_by=users["admin"].id,
            scheduled_date=sdate,
            priority=prio,
            status=st,
            started_at=(now - timedelta(days=2)) if st in {"Completed", "In Progress"} else None,
            completed_at=(now - timedelta(days=1)) if st == "Completed" else None,
            overall_remarks="Completed per SOP-402." if st == "Completed" else None,
        )
        db.session.add(insp)
        db.session.flush()
        created_inspections.append(insp)
        for item, rv in zip(items, res_vals):
            db.session.add(
                InspectionResult(
                    inspection_id=insp.id,
                    checklist_item_id=item.id,
                    result=rv,
                    remarks=("Pressure spike observed above 112 kPa during load cycle." if rv == "Fail" else ("Verified nominal." if rv == "Pass" else None)),
                    checked_by=insp_user.id if rv else None,
                    checked_at=(now - timedelta(days=1)) if rv else None,
                )
            )

    # 10. Issues & History
    iss1 = Issue(
        issue_code="ISS-2026-0001",
        title="Condenser B2 pressure valve drifting above 112 kPa",
        description="Observed intermittent high pressure on Cold Bay Condenser B2 during peak cooling load.",
        category="Pressure Anomaly",
        severity="High",
        status="In Progress",
        location_id=locations[0].id,
        asset_id=assets[1].id,
        inspection_id=created_inspections[1].id,
        reported_by=users["inspector2"].id,
        assigned_to=users["inspector1"].id,
        due_date=today + timedelta(days=3),
    )
    iss2 = Issue(
        issue_code="ISS-2026-0002",
        title="Scrubber Exhaust Fan EF-4 thermal overheating",
        description="Motor housing temperature exceeded 42°C critical threshold; bearing lubrication required.",
        category="Thermal Overheating",
        severity="Critical",
        status="Open",
        location_id=locations[3].id,
        asset_id=assets[5].id,
        reported_by=users["inspector1"].id,
        assigned_to=users["inspector1"].id,
        due_date=today - timedelta(days=1),
    )
    iss3 = Issue(
        issue_code="ISS-2026-0003",
        title="Substation fire extinguisher pressure tag update",
        description="Quarterly inspection tag replaced and cylinder pressure recertified.",
        category="Safety Compliance",
        severity="Low",
        status="Resolved",
        location_id=locations[1].id,
        asset_id=assets[2].id,
        reported_by=users["inspector1"].id,
        assigned_to=users["inspector2"].id,
        due_date=today - timedelta(days=3),
        resolved_at=now - timedelta(days=2),
    )
    db.session.add_all([iss1, iss2, iss3])
    db.session.flush()

    db.session.add_all(
        [
            IssueHistory(issue_id=iss1.id, changed_by=users["inspector2"].id, field_changed="status", old_value=None, new_value="Open", comment="Issue reported from failed checklist item."),
            IssueHistory(issue_id=iss1.id, changed_by=users["admin"].id, field_changed="status", old_value="Open", new_value="In Progress", comment="Assigned to Marcus Cole for valve calibration."),
            IssueHistory(issue_id=iss2.id, changed_by=users["inspector1"].id, field_changed="status", old_value=None, new_value="Open", comment="Critical overheating detected during walkthrough."),
            IssueHistory(issue_id=iss3.id, changed_by=users["inspector2"].id, field_changed="status", old_value="In Progress", new_value="Resolved", comment="New tag mounted and logged."),
        ]
    )

    # 11. Alerts & Notifications
    a1 = Alert(
        title="[DEMO/SIMULATED] Critical Reading on Scrubber Exhaust Fan EF-4 (AST-EF-401)",
        description="Temperature 42.8°C exceeded critical limit (40.0°C); Humidity 85.4% exceeded critical limit (84.0%).",
        severity="Critical",
        alert_type="EQUIPMENT_CRITICAL",
        location_id=locations[3].id,
        asset_id=assets[5].id,
        is_acknowledged=False,
        is_simulated_source=True,
    )
    a2 = Alert(
        title="Failed Checklist Item in INSP-2026-0002",
        description="Item 'Check coolant pressure gauge within safe band' marked FAIL at North Cold Storage Plant.",
        severity="High",
        alert_type="INSPECTION_FAILED",
        location_id=locations[0].id,
        asset_id=assets[1].id,
        inspection_id=created_inspections[1].id,
        is_acknowledged=False,
        is_simulated_source=False,
    )
    a3 = Alert(
        title="Overdue Inspection: INSP-2026-0005",
        description="Inspection 'Scrubber Exhaust Emergency Audit' scheduled for yesterday is overdue.",
        severity="High",
        alert_type="INSPECTION_OVERDUE",
        location_id=locations[3].id,
        asset_id=assets[5].id,
        inspection_id=created_inspections[4].id,
        is_acknowledged=False,
        is_simulated_source=False,
    )
    db.session.add_all([a1, a2, a3])
    db.session.flush()

    for alert in [a1, a2, a3]:
        for u in users.values():
            db.session.add(
                Notification(
                    user_id=u.id,
                    alert_id=alert.id,
                    title=alert.title,
                    message=alert.description,
                    severity=alert.severity,
                    is_read=False,
                )
            )

    db.session.commit()
