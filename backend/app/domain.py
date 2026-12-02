from enum import Enum


class AssetStatus(str, Enum):
    active = "active"
    in_repair = "in_repair"
    retired = "retired"


class UserRole(str, Enum):
    admin = "admin"
    editor = "editor"
    viewer = "viewer"


class MaintenancePriority(str, Enum):
    low = "low"
    normal = "normal"
    high = "high"
    urgent = "urgent"


class MaintenanceStatus(str, Enum):
    open = "open"
    in_progress = "in_progress"
    resolved = "resolved"
    cancelled = "cancelled"


class SoftwareLicenseType(str, Enum):
    subscription = "subscription"
    perpetual = "perpetual"
    oem = "oem"
    site = "site"


class SoftwareLicenseStatus(str, Enum):
    active = "active"
    suspended = "suspended"
    retired = "retired"
