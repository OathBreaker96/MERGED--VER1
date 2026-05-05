package com.attijari.tijloans.entity;

import jakarta.persistence.*;
import java.time.Instant;

@Entity
@Table(name = "loan_required_docs", uniqueConstraints = {
        @UniqueConstraint(columnNames = {"loan_type", "doc_name"})
})
public class LoanRequiredDoc {

    @Id
    @GeneratedValue(strategy = GenerationType.SEQUENCE, generator = "loan_req_doc_seq")
    @SequenceGenerator(name = "loan_req_doc_seq", sequenceName = "loan_req_doc_seq", allocationSize = 1)
    private Long id;

    @Column(name = "loan_type", nullable = false, length = 30)
    private String loanType;

    @Column(name = "doc_name", nullable = false, length = 100)
    private String docName;

    /** True = seeded by the system (cannot be deleted). False = added by admin. */
    @Column(name = "is_system", nullable = false)
    private boolean isSystem = false;

    @Column(name = "created_at", nullable = false, updatable = false)
    private Instant createdAt;

    @PrePersist
    protected void onCreate() {
        createdAt = Instant.now();
    }

    // Getters and setters
    public Long getId() { return id; }
    public void setId(Long id) { this.id = id; }
    public String getLoanType() { return loanType; }
    public void setLoanType(String loanType) { this.loanType = loanType; }
    public String getDocName() { return docName; }
    public void setDocName(String docName) { this.docName = docName; }
    public boolean isSystem() { return isSystem; }
    public void setSystem(boolean system) { isSystem = system; }
    public Instant getCreatedAt() { return createdAt; }
    public void setCreatedAt(Instant createdAt) { this.createdAt = createdAt; }
}
