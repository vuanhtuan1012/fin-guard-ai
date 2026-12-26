# @Author: VU Anh Tuan
# @Date:   2026-12-21 15:48:10
# @Email:  anh-tuan.vu@outlook.com
# @Last Modified by:   VU Anh Tuan
# @Last Modified time: 2026-12-25 11:50:07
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
        self.validate_source(self.source)
        self.validate_record_id(self.record_id)
        self.validate_transaction_code(self.transaction_code)
        self.validate_transaction_timestamp(self.transaction_timestamp)
        self.validate_event_type(self.event_type)
        self.validate_quantity(self.quantity, self.event_type)
        self.validate_price(self.price, self.event_type)
        self.validate_amount(self.amount, self.event_type)
        self.validate_currency(self.currency)
        self.validate_instrument_id(self.instrument_id)
        self._normalize_data()

    @staticmethod
    def validate_source(source: DataSource) -> None:
        """Validate that source is a DataSource instance."""
        if not isinstance(source, DataSource):
            raise TypeError(f"source must be a DataSource instance: '{source}'")

    @staticmethod
    def validate_record_id(record_id: str) -> None:
        """Validate that record_id is a non-empty string."""
        if not isinstance(record_id, str):
            raise TypeError(f"record_id must be a string: '{record_id}'")
        if not record_id.strip():
            raise ValueError(f"record_id cannot be empty: '{record_id}'")

    @staticmethod
    def validate_transaction_code(transaction_code: str) -> None:
        """Validate that transaction_code is a non-empty string."""
        if not isinstance(transaction_code, str):
            raise TypeError(f"transaction_code must be a string: '{transaction_code}'")
        if not transaction_code.strip():
            raise ValueError(f"transaction_code cannot be empty: '{transaction_code}'")

    @staticmethod
    def validate_transaction_timestamp(transaction_timestamp: datetime) -> None:
        """Validate that transaction_timestamp is a timezone-aware timestamp."""
        if not isinstance(transaction_timestamp, datetime):
            raise TypeError(f"transaction_timestamp must be a datetime: '{transaction_timestamp}'")
        if transaction_timestamp.utcoffset() is None:
            raise ValueError(
                f"transaction_timestamp must have a valid UTC offset: '{transaction_timestamp}'"
            )

    @staticmethod
    def validate_quantity(quantity: int, event_type: EventType) -> None:
        """Validate that quantity is a positive integer when event_type is TRADE."""
        FinancialTransaction.validate_event_type(event_type)
        if type(quantity) is not int:  # pylint: disable=unidiomatic-typecheck
            raise TypeError(f"quantity must be an integer: '{quantity}'")
        if event_type == EventType.TRADE and quantity <= 0:
            raise ValueError(
                f"quantity must be greater than zero for {event_type.value}: '{quantity}'"
            )

    @staticmethod
    def validate_price(price: Decimal, event_type: EventType) -> None:
        """Validate that price is a positive Decimal when event_type is TRADE."""
        FinancialTransaction.validate_event_type(event_type)
        if not isinstance(price, Decimal):
            raise TypeError(f"price must be a Decimal: '{price}'")
        if not price.is_finite():
            raise ValueError(f"price must be finite: '{price}'")
        if event_type == EventType.TRADE and price <= 0:
            raise ValueError(f"price must be greater than zero for {event_type.value}: '{price}'")

    @staticmethod
    def validate_amount(amount: Decimal, event_type: EventType) -> None:
        """Validate that amount is a positive Decimal when event_type is TRADE."""
        FinancialTransaction.validate_event_type(event_type)
        if not isinstance(amount, Decimal):
            raise TypeError(f"amount must be a Decimal: '{amount}'")
        if not amount.is_finite():
            raise ValueError(f"amount must be finite: '{amount}'")
        if event_type == EventType.TRADE and amount <= 0:
            raise ValueError(f"amount must be greater than zero for {event_type.value}: '{amount}'")

    @staticmethod
    def validate_currency(currency: str) -> None:
        """Validate that currency is a 3-letter uppercase code."""
        if not isinstance(currency, str):
            raise TypeError(f"currency must be a string: '{currency}'")
        if not CURRENCY_PATTERN.fullmatch(currency):
            raise ValueError(f"currency must be a 3-letter uppercase code: '{currency}'")

    @staticmethod
    def validate_event_type(event_type: EventType) -> None:
        """Validate that event_type is an EventType instance."""
        if not isinstance(event_type, EventType):
            raise TypeError(f"event_type must be an EventType instance: '{event_type}'")

    @staticmethod
    def validate_instrument_id(instrument_id: str | None) -> None:
        """Validate that instrument_id is None or a non-empty string."""
        if instrument_id is None:
            return
        if not isinstance(instrument_id, str):
            raise TypeError(f"instrument_id must be None or a string: '{instrument_id}'")
        if not instrument_id.strip():
            raise ValueError(f"instrument_id must be None or a non-empty string: '{instrument_id}'")

    def _normalize_data(self) -> None:
        """
        Normalize the transaction timestamp and identifiers.
        """
        object.__setattr__(
            self,
            "transaction_timestamp",
            self.transaction_timestamp.astimezone(UTC),
        )
        object.__setattr__(self, "record_id", self.record_id.strip())
        object.__setattr__(self, "transaction_code", self.transaction_code.strip())
        if isinstance(self.instrument_id, str):
            object.__setattr__(self, "instrument_id", self.instrument_id.strip())
