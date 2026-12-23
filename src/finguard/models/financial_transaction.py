# @Author: VU Anh Tuan
# @Date:   2026-12-21 15:48:10
# @Email:  anh-tuan.vu@outlook.com
# @Last Modified by:   VU Anh Tuan
# @Last Modified time: 2026-12-22 13:03:38
"""
Define domain models for financial transactions.
"""

import re
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from enum import Enum

CURRENCY_PATTERN = re.compile(r"[A-Z]{3}")


class DataSource(str, Enum):
    """Identify the origin of a financial transaction."""

    MARKET = "MARKET"
    BROKER = "BROKER"
    CLEARING = "CLEARING"


class EventType(str, Enum):
    """Define the type of financial event."""

    TRADE = "TRADE"


@dataclass(frozen=True, slots=True)
class FinancialTransaction:
    """Represent a normalized financial transaction from a data source."""

    source: DataSource
    record_id: str
    transaction_code: str
    transaction_timestamp: datetime
    quantity: int
    price: Decimal
    amount: Decimal
    currency: str
    event_type: EventType
    instrument_id: str | None = None

    def __post_init__(self) -> None:
        self._validate_types()
        self._validate_values()
        self._normalize_timestamp()

    def _validate_types(self) -> None:
        """Validate the types of all transaction fields."""
        if not isinstance(self.source, DataSource):
            raise TypeError("source must be a DataSource instance.")
        if not isinstance(self.record_id, str):
            raise TypeError("record_id must be a string.")
        if not isinstance(self.transaction_code, str):
            raise TypeError("transaction_code must be a string.")
        if not isinstance(self.transaction_timestamp, datetime):
            raise TypeError("transaction_timestamp must be a datetime.")
        if type(self.quantity) is not int:  # pylint: disable=unidiomatic-typecheck
            raise TypeError("quantity must be an integer.")
        if not isinstance(self.price, Decimal):
            raise TypeError("price must be a Decimal.")
        if not isinstance(self.amount, Decimal):
            raise TypeError("amount must be a Decimal.")
        if not isinstance(self.currency, str):
            raise TypeError("currency must be a string.")
        if not isinstance(self.event_type, EventType):
            raise TypeError("event_type must be an EventType instance.")
        if self.instrument_id is not None and not isinstance(self.instrument_id, str):
            raise TypeError("instrument_id must be None or a string.")

    def _validate_values(self) -> None:
        """Validate transaction field constraints."""
        if not self.record_id.strip():
            raise ValueError("record_id cannot be empty.")
        if not self.transaction_code.strip():
            raise ValueError("transaction_code cannot be empty.")
        if self.transaction_timestamp.tzinfo is None:
            raise ValueError("transaction_timestamp must be timezone-aware.")
        if self.transaction_timestamp.utcoffset() is None:
            raise ValueError("transaction_timestamp must have a valid UTC offset.")
        if self.event_type == EventType.TRADE and self.quantity <= 0:
            raise ValueError(f"quantity must be greater than zero for {self.event_type.value}")
        if not self.price.is_finite():
            raise ValueError("price must be finite.")
        if self.event_type == EventType.TRADE and self.price <= 0:
            raise ValueError(f"price must be greater than zero for {self.event_type.value}")
        if not self.amount.is_finite():
            raise ValueError("amount must be finite.")
        if self.event_type == EventType.TRADE and self.amount <= 0:
            raise ValueError(f"amount must be greater than zero for {self.event_type.value}")
        if not CURRENCY_PATTERN.fullmatch(self.currency):
            raise ValueError("currency must be a 3-letter uppercase code.")
        if self.instrument_id is not None and not self.instrument_id.strip():
            raise ValueError("instrument_id must be None or a non-empty string.")

    def _normalize_timestamp(self) -> None:
        """Convert the transaction timestamp to UTC."""
        object.__setattr__(
            self,
            "transaction_timestamp",
            self.transaction_timestamp.astimezone(UTC),
        )
