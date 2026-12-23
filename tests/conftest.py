# @Author: VU Anh Tuan
# @Date:   2026-12-21 22:38:44
# @Email:  anh-tuan.vu@outlook.com
# @Last Modified by:   VU Anh Tuan
# @Last Modified time: 2026-12-23 19:17:09
"""
Provide shared fixtures for tests.
"""

from datetime import UTC, datetime, timedelta, timezone, tzinfo
from decimal import Decimal

import pytest

from finguard.models.financial_transaction import DataSource, EventType, FinancialTransaction
from finguard.models.ingestion import IngestionError, IngestionResult


@pytest.fixture(name="valid_transaction")
def fixture_valid_transaction() -> FinancialTransaction:
    """Provide a valid financial transaction."""
    return FinancialTransaction(
        source=DataSource.MARKET,
        record_id="M001",
        transaction_code="TX100",
        transaction_timestamp=datetime(2026, 12, 20, 20, 15, 3, tzinfo=UTC),
        quantity=10,
        price=Decimal("125.05"),
        amount=Decimal("1250.50"),
        currency="EUR",
        event_type=EventType.TRADE,
    )


@pytest.fixture
def invalid_currency() -> str:
    """Provide a currency with an invalid format."""
    return "eur"


@pytest.fixture
def naive_timestamp() -> datetime:
    """Provide a naive transaction timestamp."""
    return datetime(2026, 12, 20, 20, 15, 3)


@pytest.fixture
def utc_plus_one_timestamp() -> datetime:
    """Provide a transaction timestamp with a UTC+1 offset."""
    return datetime(2026, 12, 20, 20, 15, 3, tzinfo=timezone(timedelta(hours=1)))


@pytest.fixture
def utc_minus_one_timestamp() -> datetime:
    """Provide a transaction timestamp with a UTC-1 offset."""
    return datetime(2026, 12, 20, 20, 15, 3, tzinfo=timezone(timedelta(hours=-1)))


@pytest.fixture
def undefined_offset_timestamp() -> datetime:
    """Provide a timestamp with an undefined UTC offset."""

    class InvalidTimezone(tzinfo):
        """Represent a timezone with an undefined UTC offset."""

        def utcoffset(self, dt: datetime | None) -> timedelta | None:
            return None

        def dst(self, dt: datetime | None) -> timedelta | None:
            return None

        def tzname(self, dt: datetime | None) -> str | None:
            return None

    return datetime(2026, 12, 20, 20, 15, 3, tzinfo=InvalidTimezone())


@pytest.fixture(name="valid_ingestion_error")
def fixture_valid_ingestion_error() -> IngestionError:
    """Provide a valid ingestion error."""
    return IngestionError(
        source=DataSource.MARKET,
        row_number=2,
        field="record_id",
        message="record_id cannot be empty.",
    )


@pytest.fixture
def valid_ingestion_result(valid_transaction, valid_ingestion_error) -> IngestionResult:
    """Provide a valid ingestion result"""
    return IngestionResult(
        transactions=(valid_transaction,),
        errors=(valid_ingestion_error,),
    )
