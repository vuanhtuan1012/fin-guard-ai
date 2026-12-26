# @Author: VU Anh Tuan
# @Date:   2026-12-23 19:57:06
# @Email:  anh-tuan.vu@outlook.com
# @Last Modified by:   VU Anh Tuan
# @Last Modified time: 2026-12-25 11:56:20
"""
Load and validate financial transaction data from CSV files.
"""

import csv
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, ClassVar

from finguard.exceptions import FieldParsingError
from finguard.models.financial_transaction import DataSource, EventType
from finguard.models.financial_transaction import FinancialTransaction as Transaction
from finguard.models.ingestion import IngestionError, IngestionResult


@dataclass(frozen=True, slots=True)
class CSVLoader:
    """
    Load financial transactions from a CSV file.
    """

    REQUIRED_HEADERS: ClassVar[frozenset[str]] = frozenset(
        {
            "record_id",
            "transaction_code",
            "timestamp",
            "quantity",
            "price",
            "amount",
            "currency",
            "event_type",
        }
    )

    file_path: Path
    source: DataSource

    def __post_init__(self) -> None:
        """Validate the loader configuration."""
        if not isinstance(self.file_path, Path):
            raise TypeError(f"file_path must be a Path instance: '{self.file_path}'")
        if not isinstance(self.source, DataSource):
            raise TypeError(f"source must be a DataSource instance: '{self.source}'")

    def _validate_headers(self, headers: list[str] | None) -> None:
        """Validate the CSV headers against the required schema."""
        if headers is None:
            raise ValueError("CSV file is empty.")

        header_frequencies = Counter(headers)
        duplicated_headers = sorted(
            header for header, freq in header_frequencies.items() if freq > 1
        )
        if duplicated_headers:
            raise ValueError(f"duplicated headers: '{', '.join(duplicated_headers)}'")

        missing_headers = sorted(self.REQUIRED_HEADERS - set(headers))
        if missing_headers:
            raise ValueError(f"missing required headers: '{', '.join(missing_headers)}'")

    @staticmethod
    def _parse_field(
        field: str,
        value: str | None,
        handled_exceptions: tuple[type[Exception], ...],
        converter: Callable | None = None,
        validator: Callable | None = None,
    ) -> Any:
        """Parse and validate a CSV field."""
        try:
            val = converter(value) if converter is not None else value
            if validator is not None:
                validator(val)
            return val
        except handled_exceptions as err:
            raise FieldParsingError(field=field, message=str(err)) from err

    def _parse_record(
        self, record: dict[str, str | None], line_num: int
    ) -> Transaction | IngestionError:
        """Parse a CSV record into a transaction or an ingestion error."""
        try:
            record_id = self._parse_field(
                field="record_id",
                value=record["record_id"],
                handled_exceptions=(TypeError, ValueError),
                validator=Transaction.validate_record_id,
            )
            transaction_code = self._parse_field(
                field="transaction_code",
                value=record["transaction_code"],
                handled_exceptions=(TypeError, ValueError),
                validator=Transaction.validate_transaction_code,
            )
            transaction_timestamp = self._parse_field(
                field="timestamp",
                value=record["timestamp"],
                handled_exceptions=(TypeError, ValueError),
                converter=datetime.fromisoformat,
                validator=Transaction.validate_transaction_timestamp,
            )
            event_type = self._parse_field(
                field="event_type",
                value=record["event_type"],
                handled_exceptions=(TypeError, ValueError),
                converter=EventType,
                validator=Transaction.validate_event_type,
            )
            quantity = self._parse_field(
                field="quantity",
                value=record["quantity"],
                handled_exceptions=(TypeError, ValueError),
                converter=int,
                validator=lambda val: Transaction.validate_quantity(val, event_type=event_type),
            )
            price = self._parse_field(
                field="price",
                value=record["price"],
                handled_exceptions=(TypeError, ValueError, InvalidOperation),
                converter=Decimal,
                validator=lambda val: Transaction.validate_price(val, event_type=event_type),
            )
            amount = self._parse_field(
                field="amount",
                value=record["amount"],
                handled_exceptions=(TypeError, ValueError, InvalidOperation),
                converter=Decimal,
                validator=lambda val: Transaction.validate_amount(val, event_type=event_type),
            )
            currency = self._parse_field(
                field="currency",
                value=record["currency"],
                handled_exceptions=(TypeError, ValueError),
                validator=Transaction.validate_currency,
            )
            instrument_id = self._parse_field(
                field="instrument_id",
                value=record.get("instrument_id"),
                handled_exceptions=(TypeError, ValueError),
                validator=Transaction.validate_instrument_id,
            )
        except FieldParsingError as err:
            return IngestionError(
                source=self.source,
                row_number=line_num,
                field=err.field,
                message=err.message,
            )

        try:
            return Transaction(
                source=self.source,
                record_id=record_id,
                transaction_code=transaction_code,
                transaction_timestamp=transaction_timestamp,
                quantity=quantity,
                price=price,
                amount=amount,
                currency=currency,
                event_type=event_type,
                instrument_id=instrument_id,
            )
        except (TypeError, ValueError) as err:
            return IngestionError(
                source=self.source,
                row_number=line_num,
                field=None,
                message=str(err),
            )

    def load(self) -> IngestionResult:
        """Load transactions and collect record-level errors from the CSV file."""
        if not self.file_path.is_file():
            raise ValueError(f"CSV path is not a regular file: {self.file_path}")

        with self.file_path.open(encoding="utf-8-sig", newline="") as fp:
            reader = csv.DictReader(fp, strict=True)
            self._validate_headers(reader.fieldnames)

            transactions: list[Transaction] = []
            errors: list[IngestionError] = []
            for row in reader:
                record = self._parse_record(row, reader.line_num)
                if isinstance(record, Transaction):
                    transactions.append(record)
                else:
                    errors.append(record)

        return IngestionResult(transactions=tuple(transactions), errors=tuple(errors))
