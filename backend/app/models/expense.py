from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    String,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.group import Group


class Expense(Base):
    __tablename__ = "expenses"
    __table_args__ = (
        CheckConstraint("amount_original > 0", name="amount_original_positive"),
        CheckConstraint("amount_dzd > 0", name="amount_dzd_positive"),
        CheckConstraint("exchange_rate > 0", name="exchange_rate_positive"),
        CheckConstraint("currency IN ('DZD','EUR','USD')", name="currency_allowed"),
        # Une dépense en DZD n'a ni taux ni date de taux ; une dépense en devise en a.
        CheckConstraint(
            "(currency = 'DZD' AND exchange_rate IS NULL AND rate_date IS NULL"
            " AND amount_dzd = amount_original)"
            " OR (currency <> 'DZD' AND exchange_rate IS NOT NULL"
            " AND rate_date IS NOT NULL)",
            name="currency_rate_consistency",
        ),
        Index("ix_expenses_group_date", "group_id", "expense_date"),
        Index("ix_expenses_payer", "payer_id"),
        Index("ix_expenses_creator", "created_by_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    group_id: Mapped[int] = mapped_column(ForeignKey("groups.id", ondelete="CASCADE"))
    payer_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    description: Mapped[str] = mapped_column(String(200))
    amount_original: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    currency: Mapped[str] = mapped_column(String(3))
    exchange_rate: Mapped[Decimal | None] = mapped_column(Numeric(18, 8))
    rate_date: Mapped[date | None] = mapped_column(Date)
    amount_dzd: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    expense_date: Mapped[date] = mapped_column(Date)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    group: Mapped["Group"] = relationship(back_populates="expenses")
    shares: Mapped[list["ExpenseShare"]] = relationship(
        back_populates="expense", cascade="all, delete-orphan", passive_deletes=True
    )


class ExpenseShare(Base):
    __tablename__ = "expense_shares"
    __table_args__ = (
        CheckConstraint("amount_dzd > 0", name="amount_dzd_positive"),
        Index("ix_shares_user", "user_id"),
    )

    expense_id: Mapped[int] = mapped_column(
        ForeignKey("expenses.id", ondelete="CASCADE"), primary_key=True
    )
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    amount_dzd: Mapped[Decimal] = mapped_column(Numeric(12, 2))

    expense: Mapped[Expense] = relationship(back_populates="shares")
