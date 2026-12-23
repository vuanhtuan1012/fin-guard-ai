# FinGuard AI   <!-- omit in toc -->

An AI-assisted financial data reconciliation engine that **detects transaction discrepancies** across multiple data sources and **proposes explainable** validation rules and regression tests.

- [Transaction Data Source](#transaction-data-source)
  - [Market Source](#market-source)
  - [Broker Source](#broker-source)
  - [Clearing Source](#clearing-source)
  - [Why Reconcile These Sources?](#why-reconcile-these-sources)
- [Data Flow](#data-flow)
  - [Data Sources](#data-sources)
  - [CSV Ingestion](#csv-ingestion)
  - [Normalized Data](#normalized-data)
  - [Transaction Reconciliation](#transaction-reconciliation)
  - [Reconciliation Reporting](#reconciliation-reporting)
  - [Design Principle](#design-principle)
- [Project Structure](#project-structure)
- [Technical Decisions](#technical-decisions)
  - [Domain Model](#domain-model)
  - [Financial Data Types](#financial-data-types)
  - [Timestamp Handling](#timestamp-handling)
  - [Currency Validation](#currency-validation)
  - [Domain Invariants](#domain-invariants)
  - [Duplicate Handling](#duplicate-handling)


## Transaction Data Source

FinGuard AI simulates **three independent financial data sources:** Market, Broker, and Clearing. Each source records information about financial transactions from a different operational perspective.

Although these sources **refer to the same** underlying transactions, their **records may differ** due to processing delays, data transformations, missing records, or inconsistencies between systems.

### Market Source

The Market Source **represents transaction data originating from** the trading venue or market infrastructure where financial instruments are traded.

It provides information about executed trades, including:

- Transaction codes and execution timestamps.
- Traded quantities.
- Execution prices.
- Transaction amounts and currencies.
- Financial instrument identifiers.

Its records **represent the market-side view** of executed transactions.

### Broker Source

The Broker Source **represents transaction data maintained by** a broker or financial institution acting on behalf of its clients.

Brokers receive and process execution information from trading venues and maintain their own records for internal operations, client reporting, and transaction management.

Its records may contain:

- Trade execution details received from external trading venues.
- Broker-side transaction identifiers.
- Quantities, prices, and transaction amounts.
- Timestamps reflecting the broker's own processing or recording time.

**Differences between** broker records and market records **may arise from** processing delays, data transformations, duplicate messages, or missing updates.

### Clearing Source

The Clearing Source **represents transaction data maintained by** a clearing house or clearing system.

A clearing house validates and processes trades between counterparties, helping ensure that financial obligations are correctly calculated and settled.

Its records typically contain:
- Transactions accepted for clearing.
- Confirmed quantities and prices.
- Transaction amounts and settlement-related information.
- Clearing-side transaction references and timestamps.
- Clearing records provide an additional perspective for validating whether executed trades have been correctly processed for clearing.

### Why Reconcile These Sources?

Each source maintains its own representation of a financial transaction. No single source should automatically be considered the complete and authoritative representation of all transaction data.

**Cross-source reconciliation helps** identify discrepancies such as:

- **Missing records:** A transaction exists in one source but is absent from another.
- **Duplicate records:** The same transaction is recorded multiple times within a source.
- **Timestamp discrepancies:** Sources report different execution or recording timestamps.
- **Quantity mismatches:** The reported number of traded shares differs.
- **Price mismatches:** The execution price differs between sources.
- **Amount mismatches:** The reported transaction amount is inconsistent.
- **Ambiguous matches:** Multiple records from one source could correspond to the same transaction.

FinGuard AI uses a deterministic reconciliation engine to identify and classify these discrepancies across the three sources.

The **objective is to provide explainable** reconciliation results rather than silently selecting or modifying records.


## Data Flow

FinGuard AI processes financial transaction data from three independent sources: Market, Broker, and Clearing. The ingestion pipeline normalizes raw data before passing it to the reconciliation engine.

```text
                    Raw Financial Data
                            |
             +--------------+--------------+
             |              |              |
        Market CSV      Broker CSV    Clearing CSV
             |              |              |
             +--------------+--------------+
                            |
                            v
                       CSV Loader
                     (csv_loader.py)
                            |
                 +----------+----------+
                 |                     |
                 v                     v
         Valid Transactions      Ingestion Errors
                 |                     |
                 v                     |
          FinancialTransaction         |
                 |                     |
                 +----------+----------+
                            |
                            v
                    IngestionResult
                            |
                            v
                 Reconciliation Engine
                            |
                            v
                 Reconciliation Report
```

### Data Sources

The system ingests financial transaction records from three independent sources:

- **Market:** Records originating from trading venues or market infrastructure.
- **Broker:** Records maintained by brokers or financial institutions.
- **Clearing:** Records processed by clearing systems for clearing and settlement.

Each source provides its own CSV file. Records representing the same transaction may differ due to processing delays, data transformations, or recording inconsistencies.

### CSV Ingestion

The CSV Loader is responsible for reading and normalizing raw CSV data.

Its responsibilities include:

- Reading CSV files.
- Validating required headers and file structure.
- Parsing and converting raw values into appropriate Python types.
- Creating validated `FinancialTransaction` domain objects.
- Collecting record-level ingestion errors without interrupting the processing of subsequent records.

The loader does not perform transaction matching or reconciliation.

### Normalized Data

The CSV Loader returns an `IngestionResult` containing two collections:

- **Transactions:** A tuple of successfully parsed and validated `FinancialTransaction` objects.
- **Errors:** A tuple of `IngestionError` objects describing records that could not be processed.

The ingestion process follows a partial-success strategy: valid records are retained even when other records in the same file contain errors.

Errors are handled at two levels:

| Error type              | Examples                                                             | Handling              |
|-------------------------|----------------------------------------------------------------------|-----------------------|
| **File-level errors**   | Missing file, unreadable file, missing required headers              | Raise an exception and abort ingestion |
| **Record-level errors** | Invalid timestamp, malformed decimal value, invalid transaction data | Collect an `IngestionError` and continue processing |

### Transaction Reconciliation

The Reconciliation Engine receives normalized transactions from all three sources and compares records representing the same underlying financial transactions.

Its responsibilities include:

- Matching transactions across sources.
- Detecting missing transactions.
- Identifying duplicate records.
- Detecting ambiguous matches.
- Identifying discrepancies in transaction attributes, such as timestamps, quantities, prices, and amounts.

Matching decisions are based on configurable rules, including transaction identifiers and timestamp tolerances. Each record can participate in at most one match.

### Reconciliation Reporting

The system produces a reconciliation report summarizing:

- Successfully matched transactions.
- Missing transactions by source.
- Duplicate and ambiguous records.
- Attribute discrepancies.
- Relevant ingestion errors.

The report provides traceable evidence for each identified issue.

### Design Principle

**Separation of responsibilities:** Each component handles a distinct concern. The CSV Loader is responsible for parsing and validating input data, while the Reconciliation Engine is responsible for cross-source matching and discrepancy detection.

The reconciliation process remains deterministic. AI-assisted analysis is planned as a subsequent layer to investigate findings and explain potential issues, without replacing the deterministic reconciliation logic.

## Project Structure

```text
fin-guard-ai/
│
├── datasets/
│   └── fixtures/
│       ├── broker_transactions.csv
│       ├── clearing_transactions.csv
│       └── market_transactions.csv
│
├── src/
│   └── finguard/
│       ├── __init__.py
│       ├── models/
│       │   ├── __init__.py
│       │   ├── financial_transaction.py
│       │   └── ingestion.py
│       ├── exceptions.py
│       └── ingestion/
│           ├── __init__.py
│           └── csv_loader.py
│
├── tests/
│   ├── unit/
│   │   ├── test_financial_transaction.py
│   │   ├── test_ingestion.py
│   │   └── test_csv_loader.py
│   └── conftest.py
│
├── pyproject.toml
└── README.md
```

## Technical Decisions

### Domain Model
- Use Python `dataclasses` to represent financial transactions.
- Define `FinancialTransaction` as a `frozen=True, slots=True` dataclass.
  - `frozen=True` prevents field reassignment after object creation.
  - `slots=True` prevents dynamic attribute creation and reduces memory overhead.
- Separate type validation, value validation, and timestamp normalization into dedicated methods.

### Financial Data Types
- Use `Decimal` for financial values such as `price` and `amount` to avoid floating-point precision issues.
- Use `int` for `quantity`, assuming whole-unit securities transactions in the initial scope.
- Explicitly reject `bool` values for `quantity`, even though Python considers `bool` a subclass of `int`.

### Timestamp Handling
- Require all transaction timestamps to be timezone-aware.
- Reject timestamps without a valid UTC offset.
- Normalize accepted timestamps to UTC during object initialization.
- Preserve the distinction between timezone normalization and timestamp semantics: converting timestamps to UTC does not determine whether a source timestamp represents execution time, reception time, or recording time.

### Currency Validation
- Represent currency codes as `str` rather than using a predefined `Enum`.
- Validate the format using the pattern `[A-Z]{3}`.
- Do not validate membership against the official ISO 4217 currency list in the initial version.
- This approach keeps the model extensible while enforcing a consistent format.

### Domain Invariants
- `record_id` and `transaction_code` must be non-empty strings.
- `instrument_id` is an optional identifier for the financial instrument involved in the transaction (e.g. a stock ticker or security identifier such as an ISIN). It must be non-empty when provided.
- For `TRADE` events:
  - `quantity` must be greater than zero.
  - `price` must be finite and greater than zero.
  - `amount` must be finite and greater than zero.
- Do not enforce `amount == quantity * price`.
  - The actual transaction amount may include additional fees, taxes, or adjustments.
  - Keeping these values independent allows the reconciliation engine to detect discrepancies between data sources.

### Duplicate Handling
- Do not enforce uniqueness of `record_id` at the domain model level.
- Preserve incoming records, including duplicates, during ingestion.
- Duplicate detection is the responsibility of the reconciliation layer.