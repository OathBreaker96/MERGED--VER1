-- ============================================================
-- Migration v3: Loan Required Document Templates
-- Run this ONCE against Oracle 19c.
-- Allows Super Admin to configure which documents are required
-- for each loan type, stored in the loans-service DB schema.
-- ============================================================

CREATE SEQUENCE loan_req_doc_seq START WITH 1 INCREMENT BY 1 NOCACHE;

CREATE TABLE loan_required_docs (
    id         NUMBER         DEFAULT loan_req_doc_seq.NEXTVAL PRIMARY KEY,
    loan_type  VARCHAR2(30)   NOT NULL,
    doc_name   VARCHAR2(100)  NOT NULL,
    created_at TIMESTAMP      DEFAULT SYSTIMESTAMP NOT NULL,
    CONSTRAINT uq_loan_req_doc UNIQUE (loan_type, doc_name)
);

COMMIT;
