-- ============================================================
-- Migration v2: Feature updates
-- Run this against your Oracle 19c database ONCE.
-- ============================================================

-- 1. Soft-delete: add status column to users table
--    Default is 'active'; 'inactive' means the user is logically deleted.
ALTER TABLE users ADD (status VARCHAR2(10) DEFAULT 'active' NOT NULL);

-- 2. Loan dual-approval: add charge_approved and chef_approved flags
ALTER TABLE loan_applications ADD (
    charge_approved NUMBER(1,0) DEFAULT 0 NOT NULL,
    chef_approved   NUMBER(1,0) DEFAULT 0 NOT NULL
);

-- 3. Expand status column in loan_applications to fit CANCELED_BY_CLIENT (16 chars)
--    Oracle requires a separate ALTER to modify column width.
ALTER TABLE loan_applications MODIFY (status VARCHAR2(25) DEFAULT 'PENDING' NOT NULL);

-- 4. (Optional) Add index for fast inactive-user filtering
CREATE INDEX idx_users_status ON users(status);

COMMIT;
