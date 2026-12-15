import enum
from datetime import datetime, timezone
from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    Boolean,
    DateTime,
    ForeignKey,
    Text,
    Enum as SQLEnum,
    JSON,
)
from sqlalchemy.orm import relationship
from database.connection import Base


class UserRole(str, enum.Enum):
    ADMIN = "Admin"
    PROCUREMENT_MANAGER = "Procurement Manager"


class BusinessCategory(str, enum.Enum):
    RAW_MATERIALS = "Raw Materials"
    SPARE_PARTS = "Spare Parts"
    ELECTRONIC_COMPONENTS = "Electronic Components"


class ApprovalStatus(str, enum.Enum):
    PENDING = "Pending"
    PENDING_REVIEW = "Pending Review"
    DOCS_REQUESTED = "Docs Requested"
    APPROVED = "Approved"
    REJECTED = "Rejected"


class RiskLevel(str, enum.Enum):
    LOW = "Low Risk"
    MEDIUM = "Medium Risk"
    HIGH = "High Risk"


class FinancialStability(str, enum.Enum):
    STRONG = "Strong"
    MODERATE = "Moderate"
    WEAK = "Weak"


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    user_code = Column(String(32), unique=True, nullable=False, index=True)
    full_name = Column(String(120), nullable=False)
    email = Column(String(150), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(SQLEnum(UserRole), nullable=False, default=UserRole.PROCUREMENT_MANAGER)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)


class Supplier(Base):
    __tablename__ = "suppliers"

    id = Column(Integer, primary_key=True, index=True)
    supplier_code = Column(String(32), unique=True, nullable=False, index=True)
    name = Column(String(180), nullable=False, index=True)
    contact_person = Column(String(120), nullable=False)
    contact_email = Column(String(150), nullable=False)
    contact_phone = Column(String(30), nullable=False)
    registration_number = Column(String(64), unique=True, nullable=False, index=True)
    category = Column(SQLEnum(BusinessCategory), nullable=False, index=True)
    location = Column(String(150), nullable=False)
    approval_status = Column(
        SQLEnum(ApprovalStatus), nullable=False, default=ApprovalStatus.PENDING, index=True
    )
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    documents = relationship("SupplierDocument", back_populates="supplier", uselist=False, cascade="all, delete-orphan")
    assessment = relationship("SupplierAssessment", back_populates="supplier", uselist=False, cascade="all, delete-orphan")
    risk_report = relationship("RiskReport", back_populates="supplier", uselist=False, cascade="all, delete-orphan")
    approval_logs = relationship("ApprovalLog", back_populates="supplier", cascade="all, delete-orphan")


class SupplierDocument(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)
    supplier_id = Column(Integer, ForeignKey("suppliers.id", ondelete="CASCADE"), unique=True, nullable=False)
    gst_registered = Column(Boolean, default=False, nullable=False)
    gst_number = Column(String(32), nullable=True)
    business_license = Column(Boolean, default=False, nullable=False)
    mandatory_certifications = Column(Boolean, default=False, nullable=False)
    certification_details = Column(String(200), nullable=True)
    verified_by = Column(String(64), nullable=True)
    verified_at = Column(DateTime, nullable=True)

    supplier = relationship("Supplier", back_populates="documents")


class SupplierAssessment(Base):
    __tablename__ = "assessments"

    id = Column(Integer, primary_key=True, index=True)
    supplier_id = Column(Integer, ForeignKey("suppliers.id", ondelete="CASCADE"), unique=True, nullable=False)
    delivery_capability_score = Column(Integer, nullable=False)  # 1-10
    on_time_delivery_rate = Column(Float, nullable=False)        # 0-100%
    quality_complaints_count = Column(Integer, default=0, nullable=False)
    quality_rating = Column(Integer, nullable=False)             # 1-10
    financial_stability_rating = Column(SQLEnum(FinancialStability), nullable=False)
    meets_minimum_compliance = Column(Boolean, default=True, nullable=False)
    assessor_notes = Column(Text, nullable=True)
    assessed_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    supplier = relationship("Supplier", back_populates="assessment")


class RiskReport(Base):
    __tablename__ = "risk_reports"

    id = Column(Integer, primary_key=True, index=True)
    supplier_id = Column(Integer, ForeignKey("suppliers.id", ondelete="CASCADE"), unique=True, nullable=False)
    risk_score = Column(Integer, nullable=False)
    risk_level = Column(SQLEnum(RiskLevel), nullable=False, index=True)
    reasons = Column(JSON, nullable=False)
    evaluated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    supplier = relationship("Supplier", back_populates="risk_report")


class ApprovalLog(Base):
    __tablename__ = "approval_logs"

    id = Column(Integer, primary_key=True, index=True)
    supplier_id = Column(Integer, ForeignKey("suppliers.id", ondelete="CASCADE"), nullable=False, index=True)
    manager_id = Column(String(64), nullable=False)
    previous_status = Column(String(40), nullable=False)
    new_status = Column(String(40), nullable=False)
    remarks = Column(Text, nullable=False)
    decided_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    supplier = relationship("Supplier", back_populates="approval_logs")
