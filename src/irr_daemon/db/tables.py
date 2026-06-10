from datetime import datetime
import sqlalchemy as sa
from sqlalchemy import String, Integer, Boolean, DateTime, BigInteger, Text, Enum, ForeignKey, JSON, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from irr_daemon.db.models import Base
import enum


class UserRole(str, enum.Enum):
    admin = "admin"
    operator = "operator"
    viewer = "viewer"


class PushResultStatus(str, enum.Enum):
    success = "success"
    failure = "failure"
    dry_run = "dry_run"


class SyncType(str, enum.Enum):
    fetch = "fetch"
    push = "push"
    both = "both"


class ASN(Base):
    __tablename__ = "asns"

    id: Mapped[int] = mapped_column(primary_key=True)
    asn: Mapped[int] = mapped_column(BigInteger, unique=True, nullable=False)
    as_set: Mapped[str] = mapped_column(String(255), nullable=False)
    irr_sources: Mapped[str | None] = mapped_column(String(255), nullable=True, comment="Comma-separated DB names; null=all")
    max_prefix_length_v4: Mapped[int] = mapped_column(Integer, default=24)
    max_prefix_length_v6: Mapped[int] = mapped_column(Integer, default=48)
    naming_format_v4: Mapped[str] = mapped_column(String(100), default="AS%d-PO")
    naming_format_v6: Mapped[str] = mapped_column(String(100), default="AS%d-PO-v6")
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Prefix(Base):
    __tablename__ = "prefixes"

    id: Mapped[int] = mapped_column(primary_key=True)
    asn_id: Mapped[int] = mapped_column(ForeignKey("asns.id", ondelete="CASCADE"), nullable=False)
    prefix: Mapped[str] = mapped_column(String(60), nullable=False)
    origin_asn: Mapped[int] = mapped_column(BigInteger, nullable=False)
    ip_version: Mapped[int] = mapped_column(Integer, nullable=False)
    irr_sources: Mapped[str] = mapped_column(Text, default="", comment="Comma-separated IRR DB names")
    rpki_status: Mapped[str | None] = mapped_column(String(20), nullable=True, comment="Valid/Invalid/NotFound")
    is_rpki_only: Mapped[bool] = mapped_column(Boolean, default=False)
    first_seen: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    last_seen: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        UniqueConstraint("asn_id", "prefix", "origin_asn", name="unique_prefix"),
    )

    asn_rel: Mapped["ASN"] = relationship("ASN")


class PrefixHistory(Base):
    __tablename__ = "prefix_history"

    id: Mapped[int] = mapped_column(primary_key=True)
    asn_id: Mapped[int] = mapped_column(ForeignKey("asns.id", ondelete="CASCADE"), nullable=False)
    prefix: Mapped[str] = mapped_column(String(60), nullable=False)
    origin_asn: Mapped[int] = mapped_column(BigInteger, nullable=False)
    ip_version: Mapped[int] = mapped_column(Integer, nullable=False)
    action: Mapped[str] = mapped_column(String(10), nullable=False, comment="added/removed")
    irr_sources: Mapped[str] = mapped_column(Text, default="")
    rpki_status: Mapped[str | None] = mapped_column(String(20), nullable=True)
    sync_run_id: Mapped[int | None] = mapped_column(ForeignKey("sync_runs.id", ondelete="SET NULL"), nullable=True)
    changed_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class Router(Base):
    __tablename__ = "routers"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    hostname: Mapped[str] = mapped_column(String(255), nullable=False)
    port: Mapped[int] = mapped_column(Integer, default=22)
    platform: Mapped[str] = mapped_column(String(20), nullable=False, comment="iosxr/junos/eos")
    dry_run: Mapped[bool] = mapped_column(Boolean, default=True)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    last_push_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    last_push_result: Mapped[str | None] = mapped_column(String(20), nullable=True)
    last_push_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class VaultEntry(Base):
    __tablename__ = "vault_entries"

    id: Mapped[int] = mapped_column(primary_key=True)
    router_id: Mapped[int] = mapped_column(ForeignKey("routers.id", ondelete="CASCADE"), unique=True, nullable=False)
    username: Mapped[str] = mapped_column(String(255), nullable=False)
    encrypted_password: Mapped[str | None] = mapped_column(Text, nullable=True)
    encrypted_private_key: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[UserRole] = mapped_column(Enum(UserRole), default=UserRole.viewer)
    full_name: Mapped[str | None] = mapped_column(Text, nullable=True)
    email: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    username: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str | None] = mapped_column(String(20), nullable=True)
    action: Mapped[str] = mapped_column(String(100), nullable=False)
    resource_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    resource_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    details: Mapped[str | None] = mapped_column(Text, nullable=True)
    ip_address: Mapped[str | None] = mapped_column(String(45), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class SyncRun(Base):
    __tablename__ = "sync_runs"

    id: Mapped[int] = mapped_column(primary_key=True)
    sync_type: Mapped[SyncType] = mapped_column(Enum(SyncType), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="running", comment="running/success/failure/partial")
    asns_queried: Mapped[int] = mapped_column(Integer, default=0)
    prefixes_before: Mapped[int] = mapped_column(Integer, default=0)
    prefixes_after: Mapped[int] = mapped_column(Integer, default=0)
    prefixes_added: Mapped[int] = mapped_column(Integer, default=0)
    prefixes_removed: Mapped[int] = mapped_column(Integer, default=0)
    routers_pushed: Mapped[int] = mapped_column(Integer, default=0)
    routers_succeeded: Mapped[int] = mapped_column(Integer, default=0)
    routers_failed: Mapped[int] = mapped_column(Integer, default=0)
    errors: Mapped[str | None] = mapped_column(Text, nullable=True)
    triggered_by: Mapped[str | None] = mapped_column(String(255), nullable=True, comment="schedule/user_id/manual")
    started_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class BogonPrefix(Base):
    __tablename__ = "bogon_prefixes"

    id: Mapped[int] = mapped_column(primary_key=True)
    prefix: Mapped[str] = mapped_column(String(60), nullable=False, index=True)
    ip_version: Mapped[int] = mapped_column(Integer, nullable=False)
    source: Mapped[str] = mapped_column(String(20), default="team-cymru")
    synced_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class ASNExclusion(Base):
    __tablename__ = "asn_exclusions"

    id: Mapped[int] = mapped_column(primary_key=True)
    asn: Mapped[int] = mapped_column(BigInteger, unique=True, nullable=False)
    added_by: Mapped[str] = mapped_column(String(255), nullable=False)
    added_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class ScheduleConfig(Base):
    __tablename__ = "schedule_config"

    id: Mapped[int] = mapped_column(primary_key=True)
    job_type: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, comment="fetch/push/bogon_sync")
    cron_expression: Mapped[str] = mapped_column(String(100), nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class CustomExclusion(Base):
    __tablename__ = "custom_exclusions"

    id: Mapped[int] = mapped_column(primary_key=True)
    prefix: Mapped[str] = mapped_column(String(60), nullable=False, unique=True)
    ip_version: Mapped[int] = mapped_column(Integer, nullable=False)
    added_by: Mapped[str] = mapped_column(String(255), nullable=False)
    added_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class DeviceGroup(Base):
    __tablename__ = "device_groups"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class RouterGroupMember(Base):
    __tablename__ = "router_group_members"

    router_id: Mapped[int] = mapped_column(ForeignKey("routers.id", ondelete="CASCADE"), primary_key=True)
    group_id: Mapped[int] = mapped_column(ForeignKey("device_groups.id", ondelete="CASCADE"), primary_key=True)


class ASNDeployTarget(Base):
    __tablename__ = "asn_deploy_targets"

    id: Mapped[int] = mapped_column(primary_key=True)
    asn_id: Mapped[int] = mapped_column(ForeignKey("asns.id", ondelete="CASCADE"), nullable=False)
    target_type: Mapped[str] = mapped_column(String(20), nullable=False, comment="router or group")
    target_id: Mapped[int] = mapped_column(Integer, nullable=False)

    __table_args__ = (
        UniqueConstraint("asn_id", "target_type", "target_id", name="unique_asn_target"),
    )


class RouterPrefixListScan(Base):
    __tablename__ = "router_prefix_list_scans"

    router_id: Mapped[int] = mapped_column(ForeignKey("routers.id", ondelete="CASCADE"), primary_key=True)
    managed_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    stale_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    stale_names: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    scanned_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)


class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(primary_key=True)
    notif_type: Mapped[str] = mapped_column(String(20), nullable=False, comment="info/warning/error")
    message: Mapped[str] = mapped_column(Text, nullable=False)
    dismissed: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class SystemSetting(Base):
    __tablename__ = "system_settings"

    key: Mapped[str] = mapped_column(Text, primary_key=True)
    value: Mapped[str | None] = mapped_column(Text, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)