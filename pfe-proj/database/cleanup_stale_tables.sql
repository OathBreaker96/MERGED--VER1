-- ============================================================================
-- CLEANUP: Drop stale tables from the old Educational Content & French variants
-- Run this against your Oracle DB, then restart the loans-service.
-- ============================================================================

-- 1. Drop the old Educational Content tables
DROP TABLE educational_blocks CASCADE CONSTRAINTS;
DROP TABLE educational_content CASCADE CONSTRAINTS;

-- 2. Drop the old French-variant collection tables
DROP TABLE loan_type_features_en CASCADE CONSTRAINTS;
DROP TABLE loan_type_features_fr CASCADE CONSTRAINTS;
DROP TABLE loan_type_reqs_en CASCADE CONSTRAINTS;
DROP TABLE loan_type_reqs_fr CASCADE CONSTRAINTS;

-- 3. Drop old loan data so the initializer re-seeds with cleaned schema
--    (The new tables: loan_type_features, loan_type_requirements will be created by Hibernate)
DELETE FROM loan_type_features;
DELETE FROM loan_type_requirements;
DELETE FROM loan_required_docs;
DELETE FROM loan_types;

-- 4. Drop old sequences if they exist (ignore errors if they don't)
BEGIN EXECUTE IMMEDIATE 'DROP SEQUENCE educational_content_seq'; EXCEPTION WHEN OTHERS THEN NULL; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP SEQUENCE educational_block_seq'; EXCEPTION WHEN OTHERS THEN NULL; END;
/

-- ============================================================================
-- DONE! Now restart the loans-service. Hibernate will:
--   1. Create the new clean tables (loan_type_features, loan_type_requirements)
--   2. LoanDataInitializer will re-seed all loan types with the cleaned schema
-- ============================================================================
