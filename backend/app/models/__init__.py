"""Aggregate exports for all database models."""

from app.models.alert import Alert, Notification, SystemSetting
from app.models.inspection import (
    Inspection,
    InspectionChecklistItem,
    InspectionResult,
    InspectionTemplate,
)
from app.models.issue import Issue, IssueHistory
from app.models.location import Asset, Location
from app.models.monitoring import MonitoringReading, MonitoringThreshold
from app.models.storage import StoredFile
from app.models.user import Role, TokenBlocklist, User

__all__ = [
    "Role",
    "User",
    "TokenBlocklist",
    "Location",
    "Asset",
    "MonitoringReading",
    "MonitoringThreshold",
    "InspectionTemplate",
    "InspectionChecklistItem",
    "Inspection",
    "InspectionResult",
    "Issue",
    "IssueHistory",
    "Alert",
    "Notification",
    "SystemSetting",
    "StoredFile",
]
