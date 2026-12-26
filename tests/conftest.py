# @Author: VU Anh Tuan
# @Date:   2026-12-21 22:38:44
# @Email:  anh-tuan.vu@outlook.com
# @Last Modified by:   VU Anh Tuan
# @Last Modified time: 2026-12-26 12:16:27
"""
Provide shared fixtures for tests.
"""

from collections.abc import Mapping
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from types import MappingProxyType

import pytest

from finguard.ingestion.csv_loader import CSVLoader
from finguard.models.financial_transaction import DataSource, EventType, FinancialTransaction
from finguard.models.ingestion import IngestionError, IngestionResult


@pytest.fixture(name="valid_transaction")
def fixture_valid_transaction() -> FinancialTransaction:
    """Provide a valid financial transaction."""
    return FinancialTransaction(
        source=DataSource.MARKET,
        record_id="C001",
        transaction_code="TX100",
        transaction_timestamp=datetime(2026, 12, 20, 20, 15, 4, tzinfo=UTC),
        quantity=10,
        price=Decimal("125.05"),
        amount=Decimal("1250.50"),
        currency="EUR",
        instrument_id="FR0000120271",
        event_type=EventType.TRADE,
    )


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
    """Provide a valid ingestion result."""
    return IngestionResult(
        transactions=(valid_transaction,),
        errors=(valid_ingestion_error,),
    )


@pytest.fixture
def valid_csv_loader(tmp_path: Path) -> CSVLoader:
    """Provide a valid CSV loader." """
    file_path = tmp_path / "transactions.csv"
    file_path.write_text(
        "record_id,transaction_code,timestamp,quantity,price,amount,currency,"
        "instrument_id,event_type\n"
        "C001,TX100,2026-12-20T20:15:04Z,10,125.05,1250.50,EUR,FR0000120271,TRADE\n",
        encoding="utf-8",
    )
    return CSVLoader(file_path=file_path, source=DataSource.MARKET)


@pytest.fixture
def valid_transaction_record() -> Mapping[str, str]:
    """Provide a valid transaction record."""
    return MappingProxyType(
        {
            "record_id": "C001",
            "transaction_code": "TX100",
            "timestamp": "2026-12-20T20:15:04Z",
            "quantity": "10",
            "price": "125.05",
            "amount": "1250.50",
            "currency": "EUR",
            "event_type": "TRADE",
            "instrument_id": "FR0000120271",
        }
    )
