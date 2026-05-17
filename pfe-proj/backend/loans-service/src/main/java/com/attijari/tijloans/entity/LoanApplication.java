package com.attijari.tijloans.entity;

import jakarta.persistence.*;
import java.math.BigDecimal;
import java.time.Instant;
import java.util.ArrayList;
import java.util.List;

@Entity
@Table(name = "loan_applications")
public class LoanApplication {

    @Id
    @GeneratedValue(strategy = GenerationType.SEQUENCE, generator = "loan_app_seq")
    @SequenceGenerator(name = "loan_app_seq", sequenceName = "loan_app_seq", allocationSize = 1)
    private Long id;

    @Column(name = "user_id", nullable = false)
    private Long userId;

    @OneToMany(mappedBy = "loanApplication", cascade = CascadeType.ALL, orphanRemoval = true)
    private List<LoanDocument> documents = new ArrayList<>();

    /**
     * Loan type: CREDEX, TAKSIT, ETUDES, RACHAT, AUTO_NEUF, AUTO_OCCASION,
     *            MELKI, BINAA, ARDHI, PREMIER_LOGEMENT, DARI_FI_BLEDI
     */
    @Column(name = "loan_type", nullable = false, length = 30)
    private String loanType;

    @Column(name = "amount_requested", nullable = false, precision = 19, scale = 2)
    private BigDecimal amountRequested;

    @Column(name = "duration_months", nullable = false)
    private Integer durationMonths;

    @Column(name = "purpose", length = 500)
    private String purpose;

    /**
     * Employment type: PUBLIC, PRIVATE, RETIREE, LIBERAL, TRE
     */
    @Column(name = "employment_type", nullable = false, length = 30)
    private String employmentType;

    @Column(name = "monthly_income", nullable = false, precision = 19, scale = 2)
    private BigDecimal monthlyIncome;

    // AUTO loan specific
    @Column(name = "vehicle_fiscal_power")
    private Integer vehicleFiscalPower;

    @Column(name = "vehicle_value", precision = 19, scale = 2)
    private BigDecimal vehicleValue;

    // Real-estate specific
    @Column(name = "property_value", precision = 19, scale = 2)
    private BigDecimal propertyValue;

    /**
     * Status: DRAFT, PENDING, UNDER_REVIEW, APPROVED, REJECTED, CANCELED_BY_CLIENT
     */
    @Column(name = "status", nullable = false, length = 25)
    private String status = "PENDING";

    @Column(name = "admin_notes", length = 1000)
    private String adminNotes;

    /** True once the Chargé has approved this loan application */
    @Column(name = "charge_approved", nullable = false)
    private boolean chargeApproved = false;

    /** True once the Chef d'Agence has approved this loan application */
    @Column(name = "chef_approved", nullable = false)
    private boolean chefApproved = false;

    @Column(name = "submitted_at", nullable = false, updatable = false)
    private Instant submittedAt;

    @Column(name = "updated_at")
    private Instant updatedAt;

    @PrePersist
    protected void onCreate() {
        submittedAt = Instant.now();
        updatedAt = Instant.now();
    }

    @PreUpdate
    protected void onUpdate() {
        updatedAt = Instant.now();
    }

    // Getters and setters
    public Long getId() { return id; }
    public void setId(Long id) { this.id = id; }
    public Long getUserId() { return userId; }
    public void setUserId(Long userId) { this.userId = userId; }
    public String getLoanType() { return loanType; }
    public void setLoanType(String loanType) { this.loanType = loanType; }
    public BigDecimal getAmountRequested() { return amountRequested; }
    public void setAmountRequested(BigDecimal amountRequested) { this.amountRequested = amountRequested; }
    public Integer getDurationMonths() { return durationMonths; }
    public void setDurationMonths(Integer durationMonths) { this.durationMonths = durationMonths; }
    public String getPurpose() { return purpose; }
    public void setPurpose(String purpose) { this.purpose = purpose; }
    public String getEmploymentType() { return employmentType; }
    public void setEmploymentType(String employmentType) { this.employmentType = employmentType; }
    public BigDecimal getMonthlyIncome() { return monthlyIncome; }
    public void setMonthlyIncome(BigDecimal monthlyIncome) { this.monthlyIncome = monthlyIncome; }
    public Integer getVehicleFiscalPower() { return vehicleFiscalPower; }
    public void setVehicleFiscalPower(Integer vehicleFiscalPower) { this.vehicleFiscalPower = vehicleFiscalPower; }
    public BigDecimal getVehicleValue() { return vehicleValue; }
    public void setVehicleValue(BigDecimal vehicleValue) { this.vehicleValue = vehicleValue; }
    public BigDecimal getPropertyValue() { return propertyValue; }
    public void setPropertyValue(BigDecimal propertyValue) { this.propertyValue = propertyValue; }
    public String getStatus() { return status; }
    public void setStatus(String status) { this.status = status; }
    public String getAdminNotes() { return adminNotes; }
    public void setAdminNotes(String adminNotes) { this.adminNotes = adminNotes; }
    public boolean isChargeApproved() { return chargeApproved; }
    public void setChargeApproved(boolean chargeApproved) { this.chargeApproved = chargeApproved; }
    public boolean isChefApproved() { return chefApproved; }
    public void setChefApproved(boolean chefApproved) { this.chefApproved = chefApproved; }
    public Instant getSubmittedAt() { return submittedAt; }
    public void setSubmittedAt(Instant submittedAt) { this.submittedAt = submittedAt; }
    public Instant getUpdatedAt() { return updatedAt; }
    public void setUpdatedAt(Instant updatedAt) { this.updatedAt = updatedAt; }

    public List<LoanDocument> getDocuments() { return documents; }
    public void setDocuments(List<LoanDocument> documents) { this.documents = documents; }
}
