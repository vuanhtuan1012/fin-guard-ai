# @Author: VU Anh Tuan
# @Date:   2026-12-21 22:38:19
# @Email:  anh-tuan.vu@outlook.com
# @Last Modified by:   VU Anh Tuan
# @Last Modified time: 2026-12-26 12:20:22
"""
Unit tests for financial transaction model.
"""

import dataclasses
from datetime import UTC, datetime, timedelta, timezone, tzinfo
from decimal import Decimal

import pytest

from finguard.models.financial_transaction import FinancialTransaction


@pytest.fixture(name="invalid_currency")
def fixture_invalid_currency() -> str:
    """Provide a currency with an invalid format."""
    return "eur"


@pytest.fixture(name="naive_timestamp")
def fixture_naive_timestamp() -> datetime:
    """Provide a naive transaction timestamp."""
    return datetime(2026, 12, 20, 20, 15, 3)


@pytest.fixture(name="utc_plus_one_timestamp")
def fixture_utc_plus_one_timestamp() -> datetime:
    """Provide a transaction timestamp with a UTC+1 offset."""
    return datetime(2026, 12, 20, 20, 15, 3, tzinfo=timezone(timedelta(hours=1)))


@pytest.fixture(name="utc_minus_one_timestamp")
def fixture_utc_minus_one_timestamp() -> datetime:
    """Provide a transaction timestamp with a UTC-1 offset."""
    return datetime(2026, 12, 20, 20, 15, 3, tzinfo=timezone(timedelta(hours=-1)))


@pytest.fixture(name="undefined_offset_timestamp")
def fixture_undefined_offset_timestamp() -> datetime:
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


@pytest.mark.parametrize(
    "source",
    [
        pytest.param(None, id="none_source"),
        pytest.param("market", id="string_source"),
    ],
)
def test_rejects_invalid_source(valid_transaction: FinancialTransaction, source: object):
    """Raise TypeError when source is not a DataSource instance."""
    with pytest.raises(TypeError, match="source"):
        dataclasses.replace(valid_transaction, source=source)


def test_rejects_invalid_record_id_type(valid_transaction: FinancialTransaction):
    """Raise TypeError when record_id is not a string."""
    with pytest.raises(TypeError, match="record_id"):
        dataclasses.replace(valid_transaction, record_id=1)


@pytest.mark.parametrize(
    "record_id",
    [
        pytest.param("", id="empty_record_id"),
        pytest.param("  ", id="whitespace_only_record_id"),
    ],
)
def test_rejects_invalid_record_id_value(valid_transaction: FinancialTransaction, record_id: str):
    """Raise ValueError when record_id is empty or whitespace-only."""
    with pytest.raises(ValueError, match="record_id"):
        dataclasses.replace(valid_transaction, record_id=record_id)


def test_rejects_invalid_transaction_code_type(valid_transaction: FinancialTransaction):
    """Raise TypeError when transaction_code is not a string."""
    with pytest.raises(TypeError, match="transaction_code"):
        dataclasses.replace(valid_transaction, transaction_code=100)


@pytest.mark.parametrize(
    "transaction_code",
    [
        pytest.param("", id="empty_transaction_code"),
        pytest.param("  ", id="whitespace_only_transaction_code"),
    ],
)
def test_rejects_invalid_transaction_code_value(
    valid_transaction: FinancialTransaction, transaction_code: str
):
    """Raise ValueError when transaction_code is empty or whitespace-only."""
    with pytest.raises(ValueError, match="transaction_code"):
        dataclasses.replace(valid_transaction, transaction_code=transaction_code)


def test_rejects_invalid_timestamp(valid_transaction: FinancialTransaction):
    """Raise TypeError when transaction_timestamp is not a datetime."""
    with pytest.raises(TypeError, match="transaction_timestamp"):
        dataclasses.replace(valid_transaction, transaction_timestamp="2026-12-20 20:15:03+00:00")


def test_rejects_timestamp_with_undefined_utc_offset(
    valid_transaction: FinancialTransaction, undefined_offset_timestamp: datetime
):
    """Raise ValueError when transaction_timestamp has no valid UTC offset."""
    with pytest.raises(ValueError, match="valid UTC offset"):
        dataclasses.replace(valid_transaction, transaction_timestamp=undefined_offset_timestamp)


def test_rejects_naive_timestamp(
    valid_transaction: FinancialTransaction, naive_timestamp: datetime
):
    """Raise ValueError when transaction_timestamp is a naive datetime."""
    with pytest.raises(ValueError, match="transaction_timestamp"):
        dataclasses.replace(valid_transaction, transaction_timestamp=naive_timestamp)


def test_normalizes_utc_minus_one_offset_to_utc(
    valid_transaction: FinancialTransaction, utc_minus_one_timestamp: datetime
):
    """Normalize a timestamp with a UTC-1 offset to UTC."""
    transaction = dataclasses.replace(
        valid_transaction, transaction_timestamp=utc_minus_one_timestamp
    )
    expected_timestamp = utc_minus_one_timestamp.astimezone(tz=UTC)
    assert transaction.transaction_timestamp == expected_timestamp
    assert transaction.transaction_timestamp.tzinfo == UTC


def test_normalizes_utc_plus_one_offset_to_utc(
    valid_transaction: FinancialTransaction, utc_plus_one_timestamp: datetime
):
    """Normalize a timestamp with a UTC+1 offset to UTC."""
    transaction = dataclasses.replace(
        valid_transaction, transaction_timestamp=utc_plus_one_timestamp
    )
    expected_timestamp = utc_plus_one_timestamp.astimezone(tz=UTC)
    assert transaction.transaction_timestamp == expected_timestamp
    assert transaction.transaction_timestamp.tzinfo == UTC


@pytest.mark.parametrize(
    "quantity",
    [
        pytest.param(True, id="bool_quantity"),
        pytest.param("2", id="string_quantity"),
        pytest.param(1.5, id="float_quantity"),
    ],
)
def test_rejects_invalid_quantity_type(valid_transaction: FinancialTransaction, quantity: object):
    """Raise TypeError when quantity is not an integer."""
    with pytest.raises(TypeError, match="quantity"):
        dataclasses.replace(valid_transaction, quantity=quantity)


@pytest.mark.parametrize(
    "quantity",
    [
        pytest.param(0, id="zero_quantity"),
        pytest.param(-1, id="negative_quantity"),
    ],
)
def test_rejects_invalid_quantity_value(valid_transaction: FinancialTransaction, quantity: int):
    """Raise ValueError when quantity is not positive."""

    with pytest.raises(ValueError, match="quantity"):
        dataclasses.replace(valid_transaction, quantity=quantity)


@pytest.mark.parametrize(
    "price",
    [
        pytest.param(125.05, id="float_price"),
        pytest.param("125.05", id="string_price"),
    ],
)
def test_rejects_invalid_price_type(valid_transaction: FinancialTransaction, price: object):
    """Raise TypeError when price is not a Decimal."""
    with pytest.raises(TypeError, match="price"):
        dataclasses.replace(valid_transaction, price=price)


@pytest.mark.parametrize(
    "price",
    [
        pytest.param(Decimal("Inf"), id="infinite_price"),
        pytest.param(Decimal("NaN"), id="not_a_number_price"),
        pytest.param(Decimal(0), id="zero_price"),
        pytest.param(Decimal(-10), id="negative_price"),
    ],
)
def test_rejects_invalid_price_value(valid_transaction: FinancialTransaction, price: Decimal):
    """Raise ValueError when price is non-finite or non-positive."""
    with pytest.raises(ValueError, match="price"):
        dataclasses.replace(valid_transaction, price=price)


@pytest.mark.parametrize(
    "amount",
    [
        pytest.param(125.05, id="float_amount"),
        pytest.param("125.05", id="string_amount"),
    ],
)
def test_rejects_invalid_amount_type(valid_transaction: FinancialTransaction, amount: object):
    """Raise TypeError when amount is not a Decimal."""
    with pytest.raises(TypeError, match="amount"):
        dataclasses.replace(valid_transaction, amount=amount)


@pytest.mark.parametrize(
    "amount",
    [
        pytest.param(Decimal("Inf"), id="infinite_amount"),
        pytest.param(Decimal("NaN"), id="not_a_number_amount"),
        pytest.param(Decimal(0), id="zero_amount"),
        pytest.param(Decimal(-10), id="negative_amount"),
    ],
)
def test_rejects_invalid_amount_value(valid_transaction: FinancialTransaction, amount: Decimal):
    """Raise ValueError when amount is non-finite or non-positive."""
    with pytest.raises(ValueError, match="amount"):
        dataclasses.replace(valid_transaction, amount=amount)


def test_rejects_invalid_currency_type(valid_transaction: FinancialTransaction):
    """Raise TypeError when currency is not a string."""
    with pytest.raises(TypeError, match="currency"):
        dataclasses.replace(valid_transaction, currency=2)


@pytest.mark.parametrize(
    "currency",
    [
        pytest.param("EUR", id="real_currency"),
        pytest.param("ABC", id="valid_currency_format"),
    ],
)
def test_accepts_currency_with_valid_format(valid_transaction: FinancialTransaction, currency: str):
    """Accept currency codes matching the three-letter uppercase format."""
    transaction = dataclasses.replace(valid_transaction, currency=currency)
    assert transaction.currency == currency


def test_rejects_invalid_currency_format(
    valid_transaction: FinancialTransaction, invalid_currency: str
):
    """Raise ValueError when currency does not follow the ISO 4217 format."""
    with pytest.raises(ValueError, match="currency"):
        dataclasses.replace(valid_transaction, currency=invalid_currency)


@pytest.mark.parametrize(
    "event_type",
    [
        pytest.param(None, id="none_event_type"),
        pytest.param("TRADE", id="string_event_type"),
    ],
)
def test_rejects_invalid_event_type_type(
    valid_transaction: FinancialTransaction, event_type: object
):
    """Raise TypeError when event_type is not an EventType instance."""
    with pytest.raises(TypeError, match="event_type"):
        dataclasses.replace(valid_transaction, event_type=event_type)


def test_rejects_invalid_instrument_id_type(valid_transaction: FinancialTransaction):
    """Raise TypeError when instrument_id is not a string if provided."""
    with pytest.raises(TypeError, match="instrument_id"):
        dataclasses.replace(valid_transaction, instrument_id=1)


@pytest.mark.parametrize(
    "instrument_id",
    [
        pytest.param("", id="empty_instrument_id"),
        pytest.param("  ", id="whitespace_only_instrument_id"),
    ],
)
def test_rejects_invalid_instrument_id(valid_transaction: FinancialTransaction, instrument_id: str):
    """Raise ValueError when instrument_id is provided but empty or whitespace-only."""
    with pytest.raises(ValueError, match="instrument_id"):
        dataclasses.replace(valid_transaction, instrument_id=instrument_id)


def test_accepts_none_instrument_id(valid_transaction: FinancialTransaction):
    """Accept None as a valid instrument_id value."""
    transaction = dataclasses.replace(valid_transaction, instrument_id=None)
    assert transaction.instrument_id is None
