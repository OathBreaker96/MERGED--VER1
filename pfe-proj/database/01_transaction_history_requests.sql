CREATE SEQUENCE transaction_history_reqs_seq START WITH 1 INCREMENT BY 1;

CREATE TABLE transaction_history_requests (
    id NUMBER PRIMARY KEY,
    user_id NUMBER NOT NULL,
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    status VARCHAR2(50) DEFAULT 'PENDING_CHARGE' NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at TIMESTAMP
);

exit;
