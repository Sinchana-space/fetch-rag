-- =====================================================================
-- Meridian Trust Bank (fictional) - core banking warehouse schema
-- Database: PostgreSQL 15   Schema: core
-- =====================================================================

-- Customers: one row per retail or business customer.
-- segment_cd values: RET (retail), SMB (small business), CORP (corporate), PB (private banking)
CREATE TABLE core.customers (
    customer_id      VARCHAR(12)  PRIMARY KEY,        -- format CUS-0000001
    full_name        VARCHAR(200) NOT NULL,
    segment_cd       CHAR(4)      NOT NULL,            -- RET | SMB | CORP | PB
    kyc_status       VARCHAR(10)  NOT NULL DEFAULT 'PENDING', -- PENDING | VERIFIED | REJECTED
    risk_rating      SMALLINT     CHECK (risk_rating BETWEEN 1 AND 5), -- 1 = lowest risk
    branch_id        INTEGER      REFERENCES core.branches(branch_id),
    onboarded_at     TIMESTAMP    NOT NULL,
    is_active        BOOLEAN      NOT NULL DEFAULT TRUE
);

-- Accounts: deposit and current accounts. A customer can hold many accounts.
-- acct_type_cd values: CHK (checking), SAV (savings), TD (term deposit)
CREATE TABLE core.accounts (
    account_id       VARCHAR(14)  PRIMARY KEY,        -- format ACC-0000000001
    customer_id      VARCHAR(12)  NOT NULL REFERENCES core.customers(customer_id),
    acct_type_cd     CHAR(3)      NOT NULL,            -- CHK | SAV | TD
    currency_cd      CHAR(3)      NOT NULL DEFAULT 'USD',
    current_balance  NUMERIC(18,2) NOT NULL DEFAULT 0,
    interest_rate_pct NUMERIC(5,3),                    -- annual rate, e.g. 4.250
    opened_at        DATE         NOT NULL,
    closed_at        DATE                              -- NULL while account is open
);

-- Transactions: every posted debit or credit. Partitioned by month on posted_at.
-- txn_type_cd values: DEP (deposit), WDL (withdrawal), TRF (transfer), FEE, INT (interest), CARD
-- txn_status_cd values: P (posted), R (reversed), H (on hold)
CREATE TABLE core.transactions (
    txn_id           BIGINT       PRIMARY KEY,
    account_id       VARCHAR(14)  NOT NULL REFERENCES core.accounts(account_id),
    txn_type_cd      VARCHAR(4)   NOT NULL,
    txn_status_cd    CHAR(1)      NOT NULL DEFAULT 'P', -- P | R | H
    amount           NUMERIC(18,2) NOT NULL,           -- positive = credit, negative = debit
    merchant_category_cd CHAR(4),                      -- ISO 18245 MCC, only for CARD
    posted_at        TIMESTAMP    NOT NULL,
    channel_cd       VARCHAR(6)   NOT NULL             -- BRANCH | ATM | MOBILE | WEB | API
);

-- Loans: consumer and commercial loans.
-- loan_status_cd values: CUR (current), DPD30 (30-59 days past due), DPD60 (60-89 days past due),
--   NPL (non-performing, 90+ days past due), CHG (charged off), PAID (paid off)
CREATE TABLE core.loans (
    loan_id          VARCHAR(12)  PRIMARY KEY,        -- format LN-00000001
    customer_id      VARCHAR(12)  NOT NULL REFERENCES core.customers(customer_id),
    product_cd       VARCHAR(6)   NOT NULL,            -- MORT | AUTO | PERS | SMBLOC | CRE
    principal_amt    NUMERIC(18,2) NOT NULL,
    outstanding_amt  NUMERIC(18,2) NOT NULL,
    apr_pct          NUMERIC(5,3) NOT NULL,
    loan_status_cd   VARCHAR(5)   NOT NULL DEFAULT 'CUR',
    origination_dt   DATE         NOT NULL,
    maturity_dt      DATE         NOT NULL
);

-- Branches: physical branch network.
CREATE TABLE core.branches (
    branch_id        INTEGER      PRIMARY KEY,
    branch_name      VARCHAR(100) NOT NULL,
    region_cd        VARCHAR(4)   NOT NULL             -- NE | SE | MW | WEST
);

-- Daily snapshot view used by the finance team for the NPL ratio KPI.
CREATE VIEW core.v_npl_ratio AS
SELECT
    CURRENT_DATE AS as_of_dt,
    SUM(CASE WHEN loan_status_cd IN ('NPL', 'CHG') THEN outstanding_amt ELSE 0 END)
        / NULLIF(SUM(outstanding_amt), 0) AS npl_ratio
FROM core.loans
WHERE loan_status_cd <> 'PAID';

CREATE INDEX idx_txn_account_posted ON core.transactions (account_id, posted_at);
