-- ============================================================
-- Migration v4: Seed default required documents & add is_system flag
-- Run ONCE against Oracle 19c AFTER v3_loan_required_docs.sql
-- ============================================================

-- 1. Add is_system column to distinguish built-in from custom docs
ALTER TABLE loan_required_docs ADD (is_system NUMBER(1,0) DEFAULT 0 NOT NULL);

-- 2. Seed system defaults: documents common to ALL loan types
INSERT INTO loan_required_docs (id, loan_type, doc_name, is_system)
SELECT loan_req_doc_seq.NEXTVAL, lt.loan_type, d.doc_name, 1
FROM (
    SELECT 'CREDEX'           AS loan_type FROM DUAL UNION ALL
    SELECT 'TAKSIT'           FROM DUAL UNION ALL
    SELECT 'ETUDES'           FROM DUAL UNION ALL
    SELECT 'RACHAT'           FROM DUAL UNION ALL
    SELECT 'AUTO_NEUF'        FROM DUAL UNION ALL
    SELECT 'AUTO_OCCASION'    FROM DUAL UNION ALL
    SELECT 'MELKI'            FROM DUAL UNION ALL
    SELECT 'BINAA'            FROM DUAL UNION ALL
    SELECT 'ARDHI'            FROM DUAL UNION ALL
    SELECT 'PREMIER_LOGEMENT' FROM DUAL UNION ALL
    SELECT 'DARI_FI_BLEDI'    FROM DUAL
) lt,
(
    SELECT 'CIN'            AS doc_name FROM DUAL UNION ALL
    SELECT 'BANK_STATEMENT' FROM DUAL UNION ALL
    SELECT 'UTILITY_BILL'   FROM DUAL
) d
WHERE NOT EXISTS (
    SELECT 1 FROM loan_required_docs r
    WHERE r.loan_type = lt.loan_type AND r.doc_name = d.doc_name
);

-- 3. Real-estate specific docs
INSERT INTO loan_required_docs (id, loan_type, doc_name, is_system)
SELECT loan_req_doc_seq.NEXTVAL, lt.loan_type, 'TITLE_DEED', 1
FROM (
    SELECT 'MELKI'            AS loan_type FROM DUAL UNION ALL
    SELECT 'BINAA'            FROM DUAL UNION ALL
    SELECT 'ARDHI'            FROM DUAL UNION ALL
    SELECT 'PREMIER_LOGEMENT' FROM DUAL
) lt
WHERE NOT EXISTS (
    SELECT 1 FROM loan_required_docs r
    WHERE r.loan_type = lt.loan_type AND r.doc_name = 'TITLE_DEED'
);

INSERT INTO loan_required_docs (id, loan_type, doc_name, is_system)
SELECT loan_req_doc_seq.NEXTVAL, lt.loan_type, 'BUILDING_PERMIT', 1
FROM (
    SELECT 'BINAA' AS loan_type FROM DUAL UNION ALL
    SELECT 'ARDHI' FROM DUAL
) lt
WHERE NOT EXISTS (
    SELECT 1 FROM loan_required_docs r
    WHERE r.loan_type = lt.loan_type AND r.doc_name = 'BUILDING_PERMIT'
);

-- 4. Vehicle-specific docs
INSERT INTO loan_required_docs (id, loan_type, doc_name, is_system)
SELECT loan_req_doc_seq.NEXTVAL, 'AUTO_NEUF', 'PROFORMA_INVOICE', 1 FROM DUAL
WHERE NOT EXISTS (
    SELECT 1 FROM loan_required_docs WHERE loan_type = 'AUTO_NEUF' AND doc_name = 'PROFORMA_INVOICE'
);

INSERT INTO loan_required_docs (id, loan_type, doc_name, is_system)
SELECT loan_req_doc_seq.NEXTVAL, lt.loan_type, d.doc_name, 1
FROM (SELECT 'AUTO_OCCASION' AS loan_type FROM DUAL) lt,
     (SELECT 'CARTE_GRISE' AS doc_name FROM DUAL UNION ALL SELECT 'TECHNICAL_REPORT' FROM DUAL) d
WHERE NOT EXISTS (
    SELECT 1 FROM loan_required_docs r
    WHERE r.loan_type = lt.loan_type AND r.doc_name = d.doc_name
);

-- 5. Study credit
INSERT INTO loan_required_docs (id, loan_type, doc_name, is_system)
SELECT loan_req_doc_seq.NEXTVAL, 'ETUDES', 'ENROLLMENT_CERTIFICATE', 1 FROM DUAL
WHERE NOT EXISTS (
    SELECT 1 FROM loan_required_docs WHERE loan_type = 'ETUDES' AND doc_name = 'ENROLLMENT_CERTIFICATE'
);

COMMIT;
