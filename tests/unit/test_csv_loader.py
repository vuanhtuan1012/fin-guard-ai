# @Author: VU Anh Tuan
# @Date:   2026-12-24 18:23:20
# @Email:  anh-tuan.vu@outlook.com
# @Last Modified by:   VU Anh Tuan
# @Last Modified time: 2026-12-26 13:41:24
"""
Unit tests for CSV loader.
"""

import csv
import dataclasses
from collections.abc import Mapping
from datetime import UTC, datetime
from pathlib import Path

import pytest
from pytest import FixtureRequest, MonkeyPatch

from finguard.exceptions import FieldParsingError
from finguard.ingestion.csv_loader import CSVLoader
from finguard.models.financial_transaction import FinancialTransaction
from finguard.models.ingestion import IngestionError, IngestionResult

TransactionRecord = Mapping[str, str]


def validate_positive(value: int) -> None:
    """Raise ValueError when value is zero or negative."""
    if value <= 0:
        raise ValueError(f"value must be positive: '{value}'")


@pytest.fixture(name="line_num")
def fixture_line_num() -> int:
    """Provide a valid line number."""
    return 2


# ==========================================
# __post_init__
# ==========================================
def test_rejects_non_path_filepath(valid_csv_loader: CSVLoader):
    """Raise TypeError when file_path is not a Path instance."""
    file_path = valid_csv_loader.file_path.as_posix()
    with pytest.raises(TypeError, match="file_path"):
        dataclasses.replace(valid_csv_loader, file_path=file_path)


def test_rejects_non_datasource_source(valid_csv_loader: CSVLoader):
    """Raise TypeError when source is not a DataSource instance."""
    source = valid_csv_loader.source.value
    with pytest.raises(TypeError, match="source"):
        dataclasses.replace(valid_csv_loader, source=source)


# pylint: disable=protected-access
# ==========================================
# _validate_headers
# ==========================================
def test_rejects_none_header(valid_csv_loader: CSVLoader):
    """Raise ValueError when headers is None."""
    with pytest.raises(ValueError, match="file is empty"):
        valid_csv_loader._validate_headers(None)


def test_rejects_duplicated_headers(valid_csv_loader: CSVLoader):
    """Raise ValueError when headers contain duplicates."""
    headers = ["record_id", "transaction_code", "timestamp", "transaction_code", "timestamp"]
    with pytest.raises(ValueError) as exc_info:
        valid_csv_loader._validate_headers(headers)
    assert str(exc_info.value) == "duplicated headers: 'timestamp, transaction_code'"


def test_rejects_missing_headers(valid_csv_loader: CSVLoader):
    """Raise ValueError when missing required headers."""
    headers = ["record_id", "transaction_code", "timestamp", "price", "currency"]
    with pytest.raises(ValueError) as exc_info:
        valid_csv_loader._validate_headers(headers)
    assert str(exc_info.value) == "missing required headers: 'amount, event_type, quantity'"


def test_accepts_extra_headers(valid_csv_loader: CSVLoader):
    """Accept headers containing additional columns."""
    headers = [
        "record_id",
        "transaction_code",
        "timestamp",
        "quantity",
        "price",
        "amount",
        "currency",
        "event_type",
        "extra_column",
    ]
    valid_csv_loader._validate_headers(headers)


# ==========================================
# _parse_field
# ==========================================
def test_returns_original_value_when_converter_and_validator_are_none():
    """Return the original value when converter and validator are not provided."""
    value = 2
    result = CSVLoader._parse_field(field="field", value=value, handled_exceptions=())
    assert result is value


def test_returns_converted_value_when_conversion_succeeds():
    """Return the converted value when conversion succeeds."""
    value = "2"
    expected = 2
    result = CSVLoader._parse_field(
        field="field", value=value, handled_exceptions=(), converter=int
    )
    assert result == expected


def test_returns_original_value_when_validation_succeeds():
    """Return the original value when validation succeeds."""

    value = 2
    result = CSVLoader._parse_field(
        field="field",
        value=value,
        handled_exceptions=(ValueError,),
        validator=validate_positive,
    )
    assert result is value


def test_returns_converted_value_when_conversion_and_validation_succeed():
    """Return the converted value when conversion and validation succeed."""
    value = "2"
    expected = 2
    result = CSVLoader._parse_field(
        field="field",
        value=value,
        handled_exceptions=(ValueError,),
        converter=int,
        validator=validate_positive,
    )
    assert result == expected


def test_raises_field_parsing_error_when_conversion_fails():
    """Raise FieldParsingError when conversion fails."""
    with pytest.raises(FieldParsingError) as exc_info:
        CSVLoader._parse_field(
            field="field", value="two", handled_exceptions=(ValueError,), converter=int
        )
    assert exc_info.value.field == "field"
    assert exc_info.value.message == "invalid literal for int() with base 10: 'two'"
    assert isinstance(exc_info.value.__cause__, ValueError)


def test_raises_field_parsing_error_when_validator_fails():
    """Raise FieldParsingError when validator fails."""
    with pytest.raises(FieldParsingError) as exc_info:
        CSVLoader._parse_field(
            field="field",
            value="-2",
            handled_exceptions=(ValueError,),
            converter=int,
            validator=validate_positive,
        )
    assert exc_info.value.field == "field"
    assert exc_info.value.message == "value must be positive: '-2'"
    assert isinstance(exc_info.value.__cause__, ValueError)


def test_propagates_unhandled_exception_from_converter():
    """Propagate exceptions from converter when they are not handled."""
    with pytest.raises(ValueError) as exc_info:
        CSVLoader._parse_field(
            field="field",
            value="two",
            handled_exceptions=(TypeError,),
            converter=int,
        )
    assert str(exc_info.value) == "invalid literal for int() with base 10: 'two'"


def test_propagates_unhandled_exception_from_validator():
    """Propagate exceptions from validator when they are not handled."""
    with pytest.raises(ValueError) as exc_info:
        CSVLoader._parse_field(
            field="field",
            value="-2",
            handled_exceptions=(TypeError,),
            converter=int,
            validator=validate_positive,
        )
    assert str(exc_info.value) == "value must be positive: '-2'"


# ==========================================
# _parse_record
# ==========================================
@pytest.mark.parametrize(
    ("record_id", "expected_message"),
    [
        pytest.param(2, "record_id must be a string: '2'", id="integer-value"),
        pytest.param("", "record_id cannot be empty: ''", id="empty-string"),
        pytest.param("  ", "record_id cannot be empty: '  '", id="whitespace-only"),
        pytest.param(None, "record_id must be a string: 'None'", id="none-value"),
    ],
)
def test_rejects_invalid_record_id(
    valid_csv_loader: CSVLoader,
    valid_transaction_record: TransactionRecord,
    line_num: int,
    record_id: object,
    expected_message: str,
):
    """Return an IngestionError when record_id is not a string."""
    record = {**valid_transaction_record, "record_id": record_id}

    expected = IngestionError(
        source=valid_csv_loader.source,
        row_number=line_num,
        field="record_id",
        message=expected_message,
    )

    result = valid_csv_loader._parse_record(record, line_num=line_num)
    assert result == expected


@pytest.mark.parametrize(
    ("transaction_code", "expected_message"),
    [
        pytest.param(2, "transaction_code must be a string: '2'", id="integer-value"),
        pytest.param("", "transaction_code cannot be empty: ''", id="empty-string"),
        pytest.param("  ", "transaction_code cannot be empty: '  '", id="whitespace-only"),
        pytest.param(None, "transaction_code must be a string: 'None'", id="none-value"),
    ],
)
def test_rejects_invalid_transaction_code(
    valid_csv_loader: CSVLoader,
    valid_transaction_record: TransactionRecord,
    line_num: int,
    transaction_code: object,
    expected_message: str,
):
    """Return an IngestionError when transaction_code is not a string."""
    record = {**valid_transaction_record, "transaction_code": transaction_code}

    expected = IngestionError(
        source=valid_csv_loader.source,
        row_number=line_num,
        field="transaction_code",
        message=expected_message,
    )

    result = valid_csv_loader._parse_record(record, line_num=line_num)
    assert result == expected


@pytest.mark.parametrize(
    ("timestamp", "expected_message"),
    [
        pytest.param(
            "2026-12-2020:15:04Z",
            "Invalid isoformat string: '2026-12-2020:15:04Z'",
            id="unparsable-timestamp",
        ),
        pytest.param(
            "2026-12-20T20:15:04",
            "transaction_timestamp must have a valid UTC offset: '2026-12-20 20:15:04'",
            id="naive-timestamp",
        ),
        pytest.param("", "Invalid isoformat string: ''", id="empty-string"),
        pytest.param("  ", "Invalid isoformat string: '  '", id="whitespace-only"),
        pytest.param(None, "fromisoformat: argument must be str", id="none-value"),
    ],
)
def test_rejects_invalid_timestamp(
    valid_csv_loader: CSVLoader,
    valid_transaction_record: TransactionRecord,
    line_num: int,
    timestamp: object,
    expected_message: str,
):
    """Return an IngestionError when timestamp is invalid."""
    record = {**valid_transaction_record, "timestamp": timestamp}

    expected = IngestionError(
        source=valid_csv_loader.source,
        row_number=line_num,
        field="timestamp",
        message=expected_message,
    )

    result = valid_csv_loader._parse_record(record, line_num=line_num)
    assert result == expected


@pytest.mark.parametrize(
    ("event_type", "expected_message"),
    [
        pytest.param("INVALID", "'INVALID' is not a valid EventType", id="invalid-event-type"),
        pytest.param(2, "2 is not a valid EventType", id="integer-value"),
        pytest.param("", "'' is not a valid EventType", id="empty-string"),
        pytest.param("  ", "'  ' is not a valid EventType", id="whitespace-only"),
        pytest.param(None, "None is not a valid EventType", id="none-value"),
    ],
)
def test_rejects_invalid_event_type(
    valid_csv_loader: CSVLoader,
    valid_transaction_record: TransactionRecord,
    line_num: int,
    event_type: object,
    expected_message: str,
):
    """Return an IngestionError when event_type is invalid."""
    record = {**valid_transaction_record, "event_type": event_type}

    expected = IngestionError(
        source=valid_csv_loader.source,
        row_number=line_num,
        field="event_type",
        message=expected_message,
    )

    result = valid_csv_loader._parse_record(record, line_num=line_num)
    assert result == expected


@pytest.mark.parametrize(
    ("quantity", "expected_message"),
    [
        pytest.param("2.0", "invalid literal for int() with base 10: '2.0'", id="non-parsable"),
        pytest.param(
            "-2",
            "quantity must be greater than zero for TRADE: '-2'",
            id="negative-value",
        ),
        pytest.param("0", "quantity must be greater than zero for TRADE: '0'", id="zero-value"),
        pytest.param("", "invalid literal for int() with base 10: ''", id="empty-string"),
        pytest.param("  ", "invalid literal for int() with base 10: '  '", id="whitespace-only"),
        pytest.param(
            None,
            "int() argument must be a string, a bytes-like object or a real number, not 'NoneType'",
            id="none-value",
        ),
    ],
)
def test_rejects_invalid_quantity(
    valid_csv_loader: CSVLoader,
    valid_transaction_record: TransactionRecord,
    line_num: int,
    quantity: object,
    expected_message: str,
):
    """Return an IngestionError when quantity is invalid."""
    record = {**valid_transaction_record, "quantity": quantity}

    expected = IngestionError(
        source=valid_csv_loader.source,
        row_number=line_num,
        field="quantity",
        message=expected_message,
    )

    result = valid_csv_loader._parse_record(record, line_num=line_num)
    assert result == expected


@pytest.mark.parametrize(
    ("price", "expected_message"),
    [
        pytest.param("125.O5", "[<class 'decimal.ConversionSyntax'>]", id="non-parsable"),
        pytest.param(
            "-125.05",
            "price must be greater than zero for TRADE: '-125.05'",
            id="negative-value",
        ),
        pytest.param("0", "price must be greater than zero for TRADE: '0'", id="zero-value"),
        pytest.param("NaN", "price must be finite: 'NaN'", id="not-a-number-value"),
        pytest.param("Inf", "price must be finite: 'Infinity'", id="infinite-value"),
        pytest.param("", "[<class 'decimal.ConversionSyntax'>]", id="empty-string"),
        pytest.param("  ", "[<class 'decimal.ConversionSyntax'>]", id="whitespace-only"),
        pytest.param(None, "conversion from NoneType to Decimal is not supported", id="none-value"),
    ],
)
def test_rejects_invalid_price(
    valid_csv_loader: CSVLoader,
    valid_transaction_record: TransactionRecord,
    line_num: int,
    price: object,
    expected_message: str,
):
    """Return an IngestionError when price is invalid."""
    record = {**valid_transaction_record, "price": price}

    expected = IngestionError(
        source=valid_csv_loader.source,
        row_number=line_num,
        field="price",
        message=expected_message,
    )

    result = valid_csv_loader._parse_record(record=record, line_num=line_num)
    assert result == expected


@pytest.mark.parametrize(
    ("amount", "expected_message"),
    [
        pytest.param("125O.5", "[<class 'decimal.ConversionSyntax'>]", id="non-parsable"),
        pytest.param(
            "-1250.5",
            "amount must be greater than zero for TRADE: '-1250.5'",
            id="negative-value",
        ),
        pytest.param("0", "amount must be greater than zero for TRADE: '0'", id="zero-value"),
        pytest.param("NaN", "amount must be finite: 'NaN'", id="not-a-number-value"),
        pytest.param("Inf", "amount must be finite: 'Infinity'", id="infinite-value"),
        pytest.param("", "[<class 'decimal.ConversionSyntax'>]", id="empty-string"),
        pytest.param("  ", "[<class 'decimal.ConversionSyntax'>]", id="whitespace-only"),
        pytest.param(None, "conversion from NoneType to Decimal is not supported", id="none-value"),
    ],
)
def test_rejects_invalid_amount(
    valid_csv_loader: CSVLoader,
    valid_transaction_record: TransactionRecord,
    line_num: int,
    amount: object,
    expected_message: str,
):
    """Return an IngestionError when amount is invalid."""
    record = {**valid_transaction_record, "amount": amount}

    expected = IngestionError(
        source=valid_csv_loader.source,
        row_number=line_num,
        field="amount",
        message=expected_message,
    )

    result = valid_csv_loader._parse_record(record=record, line_num=line_num)
    assert result == expected


@pytest.mark.parametrize(
    ("currency", "expected_message"),
    [
        pytest.param(2, "currency must be a string: '2'", id="integer-value"),
        pytest.param(
            "eur",
            "currency must be a 3-letter uppercase code: 'eur'",
            id="three-lowercase-letters",
        ),
        pytest.param(
            "EU",
            "currency must be a 3-letter uppercase code: 'EU'",
            id="two-letters",
        ),
        pytest.param(
            "EURO",
            "currency must be a 3-letter uppercase code: 'EURO'",
            id="four-letters",
        ),
        pytest.param("$", "currency must be a 3-letter uppercase code: '$'", id="symbol-value"),
        pytest.param("", "currency must be a 3-letter uppercase code: ''", id="empty-value"),
        pytest.param(
            "  ",
            "currency must be a 3-letter uppercase code: '  '",
            id="whitespace-only",
        ),
        pytest.param(None, "currency must be a string: 'None'", id="none-value"),
    ],
)
def test_rejects_invalid_currency(
    valid_csv_loader: CSVLoader,
    valid_transaction_record: TransactionRecord,
    line_num: int,
    currency: object,
    expected_message: str,
):
    """Return an IngestionError when currency is invalid."""
    record = {**valid_transaction_record, "currency": currency}

    expected = IngestionError(
        source=valid_csv_loader.source,
        row_number=line_num,
        field="currency",
        message=expected_message,
    )

    result = valid_csv_loader._parse_record(record=record, line_num=line_num)
    assert result == expected


@pytest.mark.parametrize(
    ("instrument_id", "expected_message"),
    [
        pytest.param(2, "instrument_id must be None or a string: '2'", id="integer-value"),
        pytest.param("", "instrument_id must be None or a non-empty string: ''", id="empty-string"),
        pytest.param(
            "  ",
            "instrument_id must be None or a non-empty string: '  '",
            id="whitespace-only",
        ),
    ],
)
def test_rejects_invalid_instrument_id(
    valid_csv_loader: CSVLoader,
    valid_transaction_record: TransactionRecord,
    line_num: int,
    instrument_id: object,
    expected_message: str,
):
    """Return an IngestionError when instrument_id is invalid."""
    record = {**valid_transaction_record, "instrument_id": instrument_id}

    expected = IngestionError(
        source=valid_csv_loader.source,
        row_number=line_num,
        field="instrument_id",
        message=expected_message,
    )

    result = valid_csv_loader._parse_record(record=record, line_num=line_num)
    assert result == expected


def test_accepts_none_instrument_id(
    valid_csv_loader: CSVLoader,
    valid_transaction_record: TransactionRecord,
    line_num: int,
):
    """Return a FinancialTransaction when instrument_id is None."""
    record = {**valid_transaction_record, "instrument_id": None}

    result = valid_csv_loader._parse_record(record=record, line_num=line_num)
    assert isinstance(result, FinancialTransaction)
    assert result.instrument_id is None


def test_accepts_missing_instrument_id(
    valid_csv_loader: CSVLoader,
    valid_transaction_record: TransactionRecord,
    line_num: int,
):
    """Return a FinancialTransaction when instrument_id is missing."""
    record = dict(valid_transaction_record)
    record.pop("instrument_id")
    assert "instrument_id" not in record

    result = valid_csv_loader._parse_record(record=record, line_num=line_num)
    assert isinstance(result, FinancialTransaction)
    assert result.instrument_id is None


def test_normalizes_transaction_identifiers(
    valid_csv_loader: CSVLoader,
    valid_transaction_record: TransactionRecord,
    line_num: int,
):
    """Return a FinancialTransaction with normalized identifiers."""
    record = {
        **valid_transaction_record,
        "record_id": " C001  ",
        "transaction_code": "  TX100 ",
        "instrument_id": " FR0000120271  ",
    }

    result = valid_csv_loader._parse_record(record=record, line_num=line_num)
    assert isinstance(result, FinancialTransaction)
    assert result.record_id == "C001"
    assert result.transaction_code == "TX100"
    assert result.instrument_id == "FR0000120271"


@pytest.mark.parametrize(
    ("timestamp", "expected_transaction_timestamp"),
    [
        pytest.param(
            "2026-12-20 20:15:03+01:00",
            datetime(2026, 12, 20, 19, 15, 3, tzinfo=UTC),
            id="utc-plus-one",
        ),
        pytest.param(
            "2026-12-20 18:15:03-01:00",
            datetime(2026, 12, 20, 19, 15, 3, tzinfo=UTC),
            id="utc-minus-one",
        ),
    ],
)
def test_normalizes_timestamp(
    valid_csv_loader: CSVLoader,
    valid_transaction_record: TransactionRecord,
    line_num: int,
    timestamp: str,
    expected_transaction_timestamp: datetime,
):
    """Return a FinancialTransaction with normalized timestamp."""
    record = {**valid_transaction_record, "timestamp": timestamp}

    result = valid_csv_loader._parse_record(record=record, line_num=line_num)
    assert isinstance(result, FinancialTransaction)
    assert result.transaction_timestamp.tzinfo is UTC
    assert result.transaction_timestamp == expected_transaction_timestamp


# pylint: enable=protected-access
# ==========================================
# load
# ==========================================
@pytest.fixture(name="file_path")
def fixture_file_path(request: FixtureRequest):
    """Resolve the file path fixture specified by the test parameter."""
    fixture_names = frozenset({"non_existing_file_path", "directory_path"})
    if request.param in fixture_names:
        return request.getfixturevalue(request.param)
    return request.param


@pytest.fixture
def non_existing_file_path(tmp_path: Path) -> Path:
    """Provide a path to a non-existing file."""
    return tmp_path / "non_existed_transactions.csv"


@pytest.fixture
def directory_path(tmp_path: Path) -> Path:
    """Provide a path to an existing directory."""
    return tmp_path


@pytest.fixture(name="valid_headers")
def fixture_valid_headers() -> str:
    """Provide valid CSV headers."""
    return (
        "record_id,transaction_code,timestamp,quantity,price,amount,currency,"
        "instrument_id,event_type\n"
    )


@pytest.fixture(name="valid_row")
def fixture_valid_row() -> str:
    """Provide a valid CSV data row."""
    return "C001,TX100,2026-12-20T20:15:04Z,10,125.05,1250.50,EUR,FR0000120271,TRADE\n"


@pytest.mark.parametrize(
    "file_path",
    [
        pytest.param("non_existing_file_path", id="non-existing-file"),
        pytest.param("directory_path", id="directory-path"),
    ],
    indirect=True,
)
def test_rejects_invalid_file_path(valid_csv_loader: CSVLoader, file_path: Path):
    """Raise ValueError when file_path is not a regular file."""
    loader = dataclasses.replace(valid_csv_loader, file_path=file_path)
    with pytest.raises(ValueError, match="not a regular file"):
        loader.load()


def test_rejects_empty_file(valid_csv_loader: CSVLoader, tmp_path: Path):
    """Raise ValueError when the CSV file is empty."""
    empty_csv_file = tmp_path / "empty_file.csv"
    empty_csv_file.write_text("", encoding="utf-8")

    loader = dataclasses.replace(valid_csv_loader, file_path=empty_csv_file)
    with pytest.raises(ValueError, match="file is empty"):
        loader.load()


def test_rejects_missing_required_headers(
    valid_csv_loader: CSVLoader, tmp_path: Path, valid_headers: str
):
    """Raise ValueError when the CSV file is missing required headers."""
    csv_file_path = tmp_path / "missing_required_headers.csv"
    csv_file_path.write_text(
        valid_headers.replace("quantity,price,amount", "quantity"),
        encoding="utf-8",
    )

    loader = dataclasses.replace(valid_csv_loader, file_path=csv_file_path)
    with pytest.raises(ValueError) as exc_info:
        loader.load()

    assert str(exc_info.value) == "missing required headers: 'amount, price'"


def test_rejects_csv_with_duplicated_headers(
    valid_csv_loader: CSVLoader, tmp_path: Path, valid_headers: str
):
    """Raise ValueError when the CSV file contains duplicated headers."""
    csv_file_path = tmp_path / "duplicated_headers.csv"
    csv_file_path.write_text(
        valid_headers.replace("event_type", "event_type,price,amount"),
        encoding="utf-8",
    )

    loader = dataclasses.replace(valid_csv_loader, file_path=csv_file_path)
    with pytest.raises(ValueError) as exc_info:
        loader.load()

    assert str(exc_info.value) == "duplicated headers: 'amount, price'"


def test_loads_valid_csv_file(valid_csv_loader: CSVLoader, valid_transaction: FinancialTransaction):
    """Return an IngestionResult containing parsed transactions."""
    result = valid_csv_loader.load()

    assert isinstance(result, IngestionResult)
    assert result.transactions == (valid_transaction,)
    assert result.errors == ()


def test_accepts_csv_with_only_headers(
    valid_csv_loader: CSVLoader,
    tmp_path: Path,
    valid_headers: str,
):
    """Return an empty IngestionResult when the CSV file contains only headers."""
    csv_file_path = tmp_path / "only_headers.csv"
    csv_file_path.write_text(valid_headers, encoding="utf-8")

    loader = dataclasses.replace(valid_csv_loader, file_path=csv_file_path)
    result = loader.load()

    assert isinstance(result, IngestionResult)
    assert result.transactions == ()
    assert result.errors == ()


def test_accepts_csv_with_extra_headers(
    valid_csv_loader: CSVLoader,
    tmp_path: Path,
    valid_transaction: FinancialTransaction,
    valid_headers: str,
    valid_row: str,
):
    """Ignore additional columns when loading CSV records."""
    csv_file_path = tmp_path / "extra_headers.csv"
    csv_file_path.write_text(
        f"{valid_headers.replace('event_type', 'event_type,additional_column')}"
        f"{valid_row.replace('TRADE', 'TRADE,ignored_value')}",
        encoding="utf-8",
    )

    loader = dataclasses.replace(valid_csv_loader, file_path=csv_file_path)
    result = loader.load()

    assert isinstance(result, IngestionResult)
    assert result.transactions == (valid_transaction,)
    assert result.errors == ()


def test_collects_errors_and_continues_loading(
    valid_csv_loader: CSVLoader,
    tmp_path: Path,
    valid_transaction: FinancialTransaction,
    valid_headers: str,
    valid_row: str,
):
    """Continue loading records when the CSV file contains invalid rows."""
    csv_file_path = tmp_path / "mixed_validity_rows.csv"
    csv_file_path.write_text(
        f"{valid_headers}{valid_row}"
        f"{valid_row.replace('C001', 'C002').replace('TX100', 'TX101').replace('EUR', 'eur')}"
        f"{valid_row.replace('C001', 'C003').replace('TX100', 'TX102')}",
        encoding="utf-8",
    )

    expected_error = IngestionError(
        source=valid_csv_loader.source,
        row_number=3,
        field="currency",
        message="currency must be a 3-letter uppercase code: 'eur'",
    )
    expected_transactions = (
        valid_transaction,
        dataclasses.replace(valid_transaction, record_id="C003", transaction_code="TX102"),
    )

    loader = dataclasses.replace(valid_csv_loader, file_path=csv_file_path)
    result = loader.load()

    assert isinstance(result, IngestionResult)
    assert result.transactions == expected_transactions
    assert result.errors == (expected_error,)


def test_loads_multiple_valid_transactions(
    valid_csv_loader: CSVLoader,
    tmp_path: Path,
    valid_transaction: FinancialTransaction,
    valid_headers: str,
    valid_row: str,
):
    """Preserve the order of transactions when loading multiple valid rows."""
    csv_file_path = tmp_path / "multiple_valid_rows.csv"
    csv_file_path.write_text(
        f"{valid_headers}{valid_row}"
        f"{valid_row.replace('C001', 'C002').replace('TX100', 'TX101')}"
        f"{valid_row.replace('C001', 'C003').replace('TX100', 'TX102')}",
        encoding="utf-8",
    )

    expected_transactions = (
        valid_transaction,
        dataclasses.replace(valid_transaction, record_id="C002", transaction_code="TX101"),
        dataclasses.replace(valid_transaction, record_id="C003", transaction_code="TX102"),
    )

    loader = dataclasses.replace(valid_csv_loader, file_path=csv_file_path)
    result = loader.load()

    assert isinstance(result, IngestionResult)
    assert result.transactions == expected_transactions
    assert result.errors == ()


def test_propagates_csv_parsing_error(
    valid_csv_loader: CSVLoader, tmp_path: Path, valid_headers: str, valid_row: str
):
    """Propagate csv.Error when the CSV file contains malformed syntax."""
    csv_file_path = tmp_path / "malformed.csv"
    csv_file_path.write_text(
        f"{valid_headers}{valid_row.replace('TX100', '"TX100')}",
        encoding="utf-8",
    )

    loader = dataclasses.replace(valid_csv_loader, file_path=csv_file_path)
    with pytest.raises(csv.Error):
        loader.load()


def test_propagates_io_error(valid_csv_loader: CSVLoader, monkeypatch: MonkeyPatch):
    """Propagate PermissionError when the CSV file cannot be opened."""
    assert valid_csv_loader.file_path.is_file() is True

    def raise_permission_error(self, *args, **kwargs):
        raise PermissionError("Permission denied.")

    monkeypatch.setattr(type(valid_csv_loader.file_path), "open", raise_permission_error)
    with pytest.raises(PermissionError, match="Permission denied"):
        valid_csv_loader.load()


def test_loads_utf8_bom_encoded_csv(
    valid_csv_loader: CSVLoader,
    tmp_path: Path,
    valid_transaction: FinancialTransaction,
    valid_headers: str,
    valid_row: str,
):
    """Load transactions successfully from a UTF-8 BOM-encoded CSV file."""
    csv_file_path = tmp_path / "utf8_with_bom.csv"
    csv_file_path.write_text(
        f"{valid_headers}{valid_row}"
        f"{valid_row.replace('C001', 'C002').replace('TX100', 'TX101')}"
        f"{valid_row.replace('C001', 'C003').replace('TX100', 'TX102')}",
        encoding="utf-8-sig",
    )

    expected_transactions = (
        valid_transaction,
        dataclasses.replace(valid_transaction, record_id="C002", transaction_code="TX101"),
        dataclasses.replace(valid_transaction, record_id="C003", transaction_code="TX102"),
    )

    loader = dataclasses.replace(valid_csv_loader, file_path=csv_file_path)
    result = loader.load()

    assert isinstance(result, IngestionResult)
    assert result.transactions == expected_transactions
    assert result.errors == ()


@pytest.mark.parametrize(
    ("error", "message"),
    [
        pytest.param(TypeError, "Transaction initialization failed.", id="type-error"),
        pytest.param(ValueError, "Transaction initialization failed.", id="value-error"),
    ],
)
def test_returns_ingestion_error_when_transaction_initialization_fails(
    valid_csv_loader: CSVLoader, monkeypatch: MonkeyPatch, error: type[Exception], message: str
):
    """Return an IngestionError when a transaction initialization fails."""

    def raise_initialization_error(self, *args, **kwargs):
        raise error(message)

    expected_error = IngestionError(
        source=valid_csv_loader.source, row_number=2, field=None, message=message
    )
    monkeypatch.setattr(FinancialTransaction, "__init__", raise_initialization_error)
    result = valid_csv_loader.load()

    assert isinstance(result, IngestionResult)
    assert result.transactions == ()
    assert result.errors == (expected_error,)
