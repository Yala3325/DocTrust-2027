"""SQLAlchemy ORM models for DocTrust 2027."""

from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, Integer, String, Text

from database import Base


class Verification(Base):
    """Stores document verification metadata, extracted text, and AI analysis JSON."""

    __tablename__ = "verifications"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    file_id = Column(String(64), unique=True, index=True, nullable=False)
    filename = Column(String(255), nullable=False)
    stored_filename = Column(String(255), nullable=True)
    document_type = Column(String(128), nullable=False, index=True)
    risk_level = Column(String(32), nullable=False, index=True)
    risk_score = Column(Integer, nullable=False)
    summary = Column(Text, nullable=False)
    analysis_json = Column(Text, nullable=False)
    extracted_text = Column(Text, nullable=False)
    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
        index=True,
    )
