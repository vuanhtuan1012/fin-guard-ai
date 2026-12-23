# @Author: VU Anh Tuan
# @Date:   2026-12-22 21:14:31
# @Email:  anh-tuan.vu@outlook.com
# @Last Modified by:   VU Anh Tuan
# @Last Modified time: 2026-12-23 19:19:30
"""
Unit tests for ingestion model.
"""

import dataclasses

import pytest

from finguard.models.financial_transaction import FinancialTransaction
from finguard.models.ingestion import IngestionError, IngestionResult


# ==========================================
# IngestionError tests
# ==========================================
@pytest.mark.parametrize(
    "source",
    [
        pytest.param(None, id="none_source"),
        pytest.param("MARKET", id="string_source"),
    ],
)
def test_rejects_invalid_source(valid_ingestion_error: IngestionError, source: object):
    """Raise TypeError when source is not a DataSource instance."""
    with pytest.raises(TypeError, match="source"):
        dataclasses.replace(valid_ingestion_error, source=source)


@pytest.mark.parametrize(
    "row_number",
    [
        pytest.param(None, id="none_row_number"),
        pytest.param(True, id="bool_row_number"),
        pytest.param("2", id="string_row_number"),
    ],
)
def test_rejects_invalid_row_number(valid_ingestion_error: IngestionError, row_number: object):
    """Raise TypeError when row_number is not an integer."""
    with pytest.raises(TypeError, match="row_number"):
        dataclasses.replace(valid_ingestion_error, row_number=row_number)


@pytest.mark.parametrize(
    "row_number",
    [
        pytest.param(0, id="zero_row_number"),
        pytest.param(-1, id="negative_row_number"),
    ],
)
def test_rejects_non_positive_row_number(valid_ingestion_error: IngestionError, row_number: int):
    """Raise ValueError when row_number is not a positive integer."""
    with pytest.raises(ValueError, match="row_number"):
        dataclasses.replace(valid_ingestion_error, row_number=row_number)


def test_rejects_invalid_field_type(valid_ingestion_error: IngestionError):
    """Raise TypeError when field is provided and is not a string."""
    with pytest.raises(TypeError, match="field"):
        dataclasses.replace(valid_ingestion_error, field=2)


@pytest.mark.parametrize(
    "field",
    [
        pytest.param("", id="empty_field"),
        pytest.param("  ", id="whitespace_only_field"),
    ],
)
def test_rejects_invalid_field_value(valid_ingestion_error: IngestionError, field: str):
    """Raise ValueError when field is empty or whitespace-only."""
    with pytest.raises(ValueError, match="field"):
        dataclasses.replace(valid_ingestion_error, field=field)


def test_accepts_none_field(valid_ingestion_error: IngestionError):
    """Accept when field is None."""
    error = dataclasses.replace(valid_ingestion_error, field=None)
    assert error.field is None


def test_rejects_invalid_message_type(valid_ingestion_error: IngestionError):
    """Raise TypeError when message is not a string."""
    with pytest.raises(TypeError, match="message"):
        dataclasses.replace(valid_ingestion_error, message=2)


@pytest.mark.parametrize(
    "message",
    [
        pytest.param("", id="empty_message"),
        pytest.param("  ", id="whitespace_only_message"),
    ],
)
def test_rejects_invalid_message_value(valid_ingestion_error: IngestionError, message: str):
    """Raise ValueError when message is empty or whitespace-only."""
    with pytest.raises(ValueError, match="message"):
        dataclasses.replace(valid_ingestion_error, message=message)


# ==========================================
# IngestionResult - transactions
# ==========================================
@pytest.fixture(name="transactions")
def fixture_transactions(request):
    """Resolve a fixture reference or return the parameter as-is."""
    fixture_names = {
        "valid_transaction",
        "list_financial_transactions",
        "item_not_a_financial_transaction",
    }

    if isinstance(request.param, str) and request.param in fixture_names:
        return request.getfixturevalue(request.param)
    return request.param


@pytest.fixture
def list_financial_transactions(valid_transaction):
    """Provide a list of financial transactions."""
    return [valid_transaction]


@pytest.fixture
def item_not_a_financial_transaction():
    """Provide a tuple containing an invalid transaction item."""
    return ("Financial Transaction",)


@pytest.mark.parametrize(
    "transactions",
    [
        pytest.param("valid_transaction", id="single_transaction"),
        pytest.param("list_financial_transactions", id="list_transactions"),
        pytest.param(None, id="none_value"),
    ],
    indirect=True,
)
def test_rejects_invalid_transactions(
    valid_ingestion_result: IngestionResult, transactions: object
):
    """Raise TypeError when transactions is not a tuple of FinancialTransactions."""
    with pytest.raises(TypeError, match="transactions"):
        dataclasses.replace(valid_ingestion_result, transactions=transactions)


@pytest.mark.parametrize(
    "transactions",
    [
        pytest.param("item_not_a_financial_transaction", id="item_not_a_financial_transaction"),
    ],
    indirect=True,
)
def test_rejects_invalid_transaction_items(
    valid_ingestion_result: IngestionResult, transactions: tuple
):
    """Raise TypeError when a transaction item is not a FinancialTransaction instance."""
    with pytest.raises(TypeError, match="transaction item"):
        dataclasses.replace(valid_ingestion_result, transactions=transactions)


def test_accepts_empty_transactions(valid_ingestion_result: IngestionResult):
    """Accept empty transactions."""
    result = dataclasses.replace(valid_ingestion_result, transactions=())
    assert result.transactions == ()


def test_accepts_valid_transactions(
    valid_ingestion_result: IngestionResult, valid_transaction: FinancialTransaction
):
    """Accept valid transactions."""
    transactions = (valid_transaction,)
    result = dataclasses.replace(valid_ingestion_result, transactions=transactions)
    assert result.transactions == transactions


# ==========================================
# IngestionResult - errors
# ==========================================
@pytest.fixture(name="errors")
def fixture_errors(request):
    """Resolve a fixture reference or return the parameter as-is."""
    fixture_names = {
        "valid_ingestion_error",
        "list_ingestion_errors",
        "item_not_an_ingestion_error",
    }

    if isinstance(request.param, str) and request.param in fixture_names:
        return request.getfixturevalue(request.param)
    return request.param


@pytest.fixture
def list_ingestion_errors(valid_ingestion_error):
    """Provide a list of ingestion errors."""
    return [valid_ingestion_error]


@pytest.fixture
def item_not_an_ingestion_error():
    """Provide a tuple containing an invalid ingestion error item."""
    return ("Ingestion Error",)


@pytest.mark.parametrize(
    "errors",
    [
        pytest.param("valid_ingestion_error", id="single_error"),
        pytest.param("list_ingestion_errors", id="list_errors"),
        pytest.param(None, id="none_value"),
    ],
    indirect=True,
)
def test_rejects_invalid_errors(valid_ingestion_result: IngestionResult, errors: object):
    """Raise TypeError when errors is not a tuple of Ingestion Errors."""
    with pytest.raises(TypeError, match="errors"):
        dataclasses.replace(valid_ingestion_result, errors=errors)


@pytest.mark.parametrize(
    "errors",
    [
        pytest.param("item_not_an_ingestion_error", id="item_not_an_ingestion_error"),
    ],
    indirect=True,
)
def test_rejects_invalid_error_items(valid_ingestion_result: IngestionResult, errors: tuple):
    """Raise TypeError when an error item is not an IngestionError instance."""
    with pytest.raises(TypeError, match="error item"):
        dataclasses.replace(valid_ingestion_result, errors=errors)


def test_accepts_empty_errors(valid_ingestion_result: IngestionResult):
    """Accept empty errors."""
    result = dataclasses.replace(valid_ingestion_result, errors=())
    assert result.errors == ()


def test_accepts_valid_errors(
    valid_ingestion_result: IngestionResult, valid_ingestion_error: IngestionError
):
    """Accept valid errors."""
    errors = (valid_ingestion_error,)
    result = dataclasses.replace(valid_ingestion_result, errors=errors)
    assert result.errors == errors
