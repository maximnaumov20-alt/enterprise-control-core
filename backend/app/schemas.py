from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator

from app.domain import (
    AssetStatus,
    UserRole,
    MaintenancePriority,
    MaintenanceStatus,
    SoftwareLicenseType,
    SoftwareLicenseStatus,
)


class AssetCreate(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    asset_tag: str = Field(min_length=1, max_length=80)
    category: str = Field(min_length=1, max_length=80)
    manufacturer: str | None = Field(default=None, max_length=120)
    model: str | None = Field(default=None, max_length=120)
    serial_number: str | None = Field(default=None, max_length=120)
    assigned_to: str | None = Field(default=None, max_length=160)
    status: AssetStatus = AssetStatus.active


class AssetUpdate(BaseModel):
    expected_version: int = Field(ge=1)
    name: str | None = Field(default=None, min_length=1, max_length=160)
    category: str | None = Field(default=None, min_length=1, max_length=80)
    manufacturer: str | None = Field(default=None, max_length=120)
    model: str | None = Field(default=None, max_length=120)
    serial_number: str | None = Field(default=None, max_length=120)
    assigned_to: str | None = Field(default=None, max_length=160)
    status: AssetStatus | None = None


class AssetBulkUpdate(BaseModel):
    asset_ids: list[int] = Field(min_length=1, max_length=100)
    versions: dict[int, int] = Field(min_length=1, max_length=100)
    status: AssetStatus | None = None
    assigned_to: str | None = Field(default=None, max_length=160)

    @model_validator(mode="after")
    def validate_bulk_update(self):
        if len(self.asset_ids) != len(set(self.asset_ids)):
            raise ValueError("asset_ids must not contain duplicates")
        if set(self.versions) != set(self.asset_ids):
            raise ValueError("versions must contain exactly one version for every asset_id")
        if any(version < 1 for version in self.versions.values()):
            raise ValueError("asset versions must be positive integers")
        if any(asset_id <= 0 for asset_id in self.asset_ids):
            raise ValueError("asset_ids must contain positive integers")
        if "status" in self.model_fields_set and self.status is None:
            raise ValueError("status cannot be null")
        if not ({"status", "assigned_to"} & self.model_fields_set):
            raise ValueError("At least one field to update is required")
        if self.assigned_to is not None:
            self.assigned_to = self.assigned_to.strip() or None
        return self


class AssetRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    asset_tag: str
    category: str
    manufacturer: str | None
    model: str | None
    serial_number: str | None
    assigned_to: str | None
    status: AssetStatus
    created_at: datetime
    updated_at: datetime
    version: int


class DepartmentCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    code: str = Field(min_length=1, max_length=40)


class DepartmentUpdate(BaseModel):
    expected_version: int = Field(gt=0)
    name: str | None = Field(default=None, min_length=1, max_length=120)
    code: str | None = Field(default=None, min_length=1, max_length=40)


class DepartmentRead(BaseModel):
    id: int
    name: str
    code: str
    created_at: datetime
    version: int


class EmployeeCreate(BaseModel):
    employee_number: str = Field(min_length=1, max_length=40)
    full_name: str = Field(min_length=1, max_length=160)
    department_id: int | None = Field(default=None, gt=0)
    email: EmailStr | None = None
    job_title: str | None = Field(default=None, max_length=120)
    phone: str | None = Field(default=None, max_length=40)


class EmployeeUpdate(BaseModel):
    expected_version: int = Field(gt=0)
    employee_number: str | None = Field(default=None, min_length=1, max_length=40)
    full_name: str | None = Field(default=None, min_length=1, max_length=160)
    department_id: int | None = Field(default=None, gt=0)
    email: EmailStr | None = None
    job_title: str | None = Field(default=None, max_length=120)
    phone: str | None = Field(default=None, max_length=40)
    is_active: bool | None = None


class EmployeeRead(BaseModel):
    id: int
    employee_number: str
    full_name: str
    department_id: int | None
    email: EmailStr | None
    job_title: str | None
    phone: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime
    version: int


class MaintenanceRequestCreate(BaseModel):
    asset_id: int = Field(gt=0)
    title: str = Field(min_length=1, max_length=160)
    description: str = Field(min_length=1, max_length=4000)
    priority: MaintenancePriority = MaintenancePriority.normal


class MaintenanceRequestUpdate(BaseModel):
    expected_version: int = Field(gt=0)
    title: str | None = Field(default=None, min_length=1, max_length=160)
    description: str | None = Field(default=None, min_length=1, max_length=4000)
    priority: MaintenancePriority | None = None
    status: MaintenanceStatus | None = None
    assigned_to_user_id: int | None = Field(default=None, gt=0)


class MaintenanceRequestRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    asset_id: int
    requested_by_user_id: int
    assigned_to_user_id: int | None
    title: str
    description: str
    priority: MaintenancePriority
    status: MaintenanceStatus
    created_at: datetime
    updated_at: datetime
    resolved_at: datetime | None
    version: int


class SoftwareLicenseCreate(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    publisher: str | None = Field(default=None, max_length=120)
    version: str | None = Field(default=None, max_length=80)
    license_type: SoftwareLicenseType
    license_reference: str | None = Field(default=None, max_length=120)
    seats_total: int = Field(ge=1, le=1000000)
    seats_used: int = Field(default=0, ge=0, le=1000000)
    purchased_at: date | None = None
    expires_at: date | None = None
    status: SoftwareLicenseStatus = SoftwareLicenseStatus.active
    notes: str | None = Field(default=None, max_length=4000)

    @model_validator(mode="after")
    def validate_seat_counts(self):
        if self.seats_used > self.seats_total:
            raise ValueError("seats_used cannot exceed seats_total")
        if self.purchased_at and self.expires_at and self.expires_at < self.purchased_at:
            raise ValueError("expires_at cannot be earlier than purchased_at")
        return self


class SoftwareLicenseUpdate(BaseModel):
    expected_version: int = Field(ge=1)
    name: str | None = Field(default=None, min_length=1, max_length=160)
    publisher: str | None = Field(default=None, max_length=120)
    version: str | None = Field(default=None, max_length=80)
    license_type: SoftwareLicenseType | None = None
    license_reference: str | None = Field(default=None, max_length=120)
    seats_total: int | None = Field(default=None, ge=1, le=1000000)
    seats_used: int | None = Field(default=None, ge=0, le=1000000)
    purchased_at: date | None = None
    expires_at: date | None = None
    status: SoftwareLicenseStatus | None = None
    notes: str | None = Field(default=None, max_length=4000)


class SoftwareLicenseRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    publisher: str | None
    version: str | None
    license_type: SoftwareLicenseType
    license_reference: str | None
    seats_total: int
    seats_used: int
    purchased_at: date | None
    expires_at: date | None
    status: SoftwareLicenseStatus
    notes: str | None
    created_at: datetime
    updated_at: datetime
    record_version: int


class PasswordChange(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=12, max_length=128)


class UserCreate(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=1, max_length=160)
    password: str = Field(min_length=12, max_length=128)
    role: UserRole


class UserUpdate(BaseModel):
    expected_version: int = Field(gt=0)
    full_name: str | None = Field(default=None, min_length=1, max_length=160)
    role: UserRole | None = None
    is_active: bool | None = None


class UserRead(BaseModel):
    id: int
    email: EmailStr
    full_name: str
    role: UserRole
    is_active: bool
    organization_id: int
    created_at: datetime
    version: int


class TokenRead(BaseModel):
    access_token: str | None = None
    token_type: str = "bearer"
    expires_in: int
    mfa_required: bool = False
    challenge_token: str | None = None
    challenge_expires_in: int | None = None


class MfaChallengeVerify(BaseModel):
    challenge_token: str = Field(min_length=32, max_length=128)
    code: str = Field(min_length=6, max_length=64)


class MfaEnrollmentStart(BaseModel):
    current_password: str = Field(min_length=1, max_length=256)


class MfaEnrollmentConfirm(BaseModel):
    code: str = Field(min_length=6, max_length=6, pattern=r"^[0-9]{6}$")


class MfaDisable(BaseModel):
    current_password: str = Field(min_length=1, max_length=256)
    code: str = Field(min_length=6, max_length=64)


class MfaRecoveryRegenerate(BaseModel):
    current_password: str = Field(min_length=1, max_length=256)
    code: str = Field(min_length=6, max_length=6, pattern=r"^[0-9]{6}$")


class AuthSessionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    created_at: datetime
    expires_at: datetime
    last_seen_at: datetime
    revoked_at: datetime | None


class CurrentUserRead(UserRead):
    organization_name: str

