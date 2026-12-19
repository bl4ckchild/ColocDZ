from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    String,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.group import Group
from app.models.enums import SettlementStatus


class Settlement(Base):
    __tablename__ = "settlements"
    __table_args__ = (
        CheckConstraint("amount_dzd > 0", name="amount_dzd_positive"),
        CheckConstraint("debtor_id <> creditor_id", name="distinct_parties"),
        CheckConstraint(
            "status IN ('PENDING','CONFIRMED','REJECTED','CANCELLED')",
            name="status_allowed",
        ),
        # Un seul règlement PENDING par groupe, garanti par la base elle-même.
        Index(
            "uq_one_pending_per_group",
            "group_id",
            unique=True,
            postgresql_where=text("status = 'PENDING'"),
        ),
        Index("ix_settlements_group_status", "group_id", "status"),
        Index("ix_settlements_debtor", "debtor_id"),
        Index("ix_settlements_creditor", "creditor_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    group_id: Mapped[int] = mapped_column(ForeignKey("groups.id", ondelete="CASCADE"))
    debtor_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    creditor_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    amount_dzd: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    status: Mapped[str] = mapped_column(
        String(9),
        server_default=SettlementStatus.PENDING.value,
        default=SettlementStatus.PENDING,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    group: Mapped["Group"] = relationship(back_populates="settlements")
