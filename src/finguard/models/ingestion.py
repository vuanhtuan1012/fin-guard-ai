# @Author: VU Anh Tuan
# @Date:   2026-12-22 19:16:10
# @Email:  anh-tuan.vu@outlook.com
# @Last Modified by:   VU Anh Tuan
# @Last Modified time: 2026-12-23 02:49:23
"""
Define domain models for ingestions.
"""

from dataclasses import dataclass

from .financial_transaction import DataSource, FinancialTransaction


@dataclass(frozen=True, slots=True)
class IngestionError:
    """Represent an ingestion error from a data source."""

    source: DataSource
    row_number: int
    field: str | None
    message: str

    def __post_init__(self) -> None:
        self._validate_types()
        self._validate_values()

    def _validate_types(self) -> None:
        """Validate the types of all ingestion error fields."""
        if not isinstance(self.source, DataSource):
            raise TypeError("source must be a DataSource instance.")
        if type(self.row_number) is not int:  # pylint: disable=unidiomatic-typecheck
            raise TypeError("row_number must be an integer.")
        if self.field is not None and not isinstance(self.field, str):
            raise TypeError("field must be a string or None.")
        if not isinstance(self.message, str):
            raise TypeError("message must be a string.")

    def _validate_values(self) -> None:
        """Validate ingestion error field constraints."""
        if self.row_number <= 0:
            raise ValueError("row_number must be a positive integer.")
        if self.field is not None and not self.field.strip():
            raise ValueError("field must be None or non-empty string.")
        if not self.message.strip():
            raise ValueError("message cannot be empty.")


@dataclass(frozen=True, slots=True)
class IngestionResult:
    """Represent an ingestion result from a data source"""

    transactions: tuple[FinancialTransaction, ...]
    errors: tuple[IngestionError, ...]

    def __post_init__(self) -> None:
        self._validate_types()

    def _validate_types(self) -> None:
        """Validate the types of all ingestion result fields."""
        if not isinstance(self.transactions, tuple):
            raise TypeError("transactions must be a tuple.")
        if not all(isinstance(item, FinancialTransaction) for item in self.transactions):
            raise TypeError("every transaction item must be a FinancialTransaction instance.")
        if not isinstance(self.errors, tuple):
            raise TypeError("errors must be a tuple.")
        if not all(isinstance(item, IngestionError) for item in self.errors):
            raise TypeError("every error item must be an IngestionError instance.")
