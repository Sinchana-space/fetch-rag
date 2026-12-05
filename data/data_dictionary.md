# Meridian Trust Bank - Data Dictionary

Owner: Data Platform team. Last reviewed: 2024-10-15. Meridian Trust Bank is a fictional bank used for demos.

## Overview

The `core` schema in the PostgreSQL warehouse holds the bank's system-of-record data, loaded nightly at 02:00 UTC from the core banking platform. Analysts should query views where they exist instead of raw tables.

## Key business definitions

### Net Interest Income (NII)
Interest earned on loans and securities minus interest paid on deposits and borrowings. Reported quarterly by Finance; it is not stored in the warehouse as a single column.

### Non-Performing Loan (NPL)
A loan with `loan_status_cd = 'NPL'`, meaning 90 or more days past due. Charged-off loans (`CHG`) are also counted in the NPL ratio. The official KPI is exposed in the view `core.v_npl_ratio`.

### Active customer
A customer with `is_active = TRUE` and at least one transaction with `txn_status_cd = 'P'` in the last 90 days.

### Customer segment
Stored in `customers.segment_cd`: RET (retail), SMB (small business), CORP (corporate) and PB (private banking).

## Table notes

### customers
- `customer_id` is the business key, format `CUS-0000001`.
- `kyc_status` must be `VERIFIED` before any account can be opened.
- `risk_rating` ranges from 1 (lowest risk) to 5 (highest risk).

### accounts
- `current_balance` is updated intraday; use it for point-in-time balance only.
- `closed_at` is NULL while the account is open.

### transactions
- `amount` is signed: positive values are credits, negative values are debits.
- Reversed transactions keep their original row with `txn_status_cd = 'R'`; always filter `txn_status_cd = 'P'` for financial totals.
- The table is partitioned by month on `posted_at`; always filter on `posted_at` for performance.

### loans
- `outstanding_amt` is the remaining principal; `principal_amt` is the original amount.
- Days-past-due buckets: `DPD30` (30-59 days), `DPD60` (60-89 days), `NPL` (90+ days).

## Data quality rules

| Rule ID | Table | Rule | Severity |
|---------|-------|------|----------|
| DQ-001 | customers | `customer_id` is unique and not null | Critical |
| DQ-007 | transactions | `merchant_category_cd` is null unless `txn_type_cd = 'CARD'` | Warning |
| DQ-012 | loans | `outstanding_amt <= principal_amt` | Critical |
| DQ-015 | accounts | `closed_at >= opened_at` when not null | Warning |

## Access and PII

Columns `customers.full_name` and any account numbers are PII. Access requires the `pii_reader` role, approved by the Data Governance Council. Exports of PII outside the warehouse are prohibited.
