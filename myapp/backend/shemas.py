from datetime import datetime, timezone

from sqlalchemy import DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from myapp.backend.db.connect import Base


class Link(Base):
    __tablename__ = "urls"
    id: Mapped[int] = mapped_column(primary_key=True)
    link_orig: Mapped[str] = mapped_column(String(2048), unique=True)
    short_code: Mapped[str | None] = mapped_column(String(12), unique=True, index=True, nullable=True)
    clicks: Mapped[int] = mapped_column(default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
