package com.attijari.tijloans.entity;

import jakarta.persistence.*;
import java.util.List;

@Entity
@Table(name = "loan_types")
public class LoanType {

    @Id
    @GeneratedValue(strategy = GenerationType.SEQUENCE, generator = "loan_type_seq")
    @SequenceGenerator(name = "loan_type_seq", sequenceName = "loan_type_seq", allocationSize = 1)
    private Long id;

    @Column(unique = true, nullable = false)
    private String code;

    @Column(nullable = false)
    private String icon;

    @Column(name = "translation_key", nullable = false)
    private String translationKey;

    @Column(nullable = false)
    private boolean active = true;

    // Simulation params
    @Column(nullable = false)
    private Double margin;

    @Column(name = "max_amount_allowed")
    private Double maxAmountAllowed;

    @Column(name = "max_duration_allowed")
    private Integer maxDurationAllowed;

    @Column(name = "show_vehicle", nullable = false)
    private boolean showVehicle;

    @Column(name = "show_property", nullable = false)
    private boolean showProperty;

    // Catalog texts (single language — translation handled by frontend)
    @Column(name = "catalog_max_amount")
    private String catalogMaxAmount;

    @Column(name = "catalog_duration")
    private String catalogDuration;

    @ElementCollection(fetch = FetchType.EAGER)
    @CollectionTable(name = "loan_type_features", joinColumns = @JoinColumn(name = "loan_type_id"))
    @Column(name = "feature")
    private List<String> features;

    // Details texts (single language — translation handled by frontend)
    @Column(name = "description", length = 1000)
    private String description;

    @Column(name = "limits_text", length = 500)
    private String limitsText;

    @Column(name = "duration_text", length = 500)
    private String durationText;

    @Column(name = "interest_rate_text", length = 500)
    private String interestRateText;

    @Column(name = "partners", length = 500)
    private String partners;

    @ElementCollection(fetch = FetchType.EAGER)
    @CollectionTable(name = "loan_type_requirements", joinColumns = @JoinColumn(name = "loan_type_id"))
    @Column(name = "requirement")
    private List<String> requirements;

    // Getters and Setters
    public Long getId() { return id; }
    public void setId(Long id) { this.id = id; }
    public String getCode() { return code; }
    public void setCode(String code) { this.code = code; }
    public String getIcon() { return icon; }
    public void setIcon(String icon) { this.icon = icon; }
    public String getTranslationKey() { return translationKey; }
    public void setTranslationKey(String translationKey) { this.translationKey = translationKey; }
    public boolean isActive() { return active; }
    public void setActive(boolean active) { this.active = active; }
    public Double getMargin() { return margin; }
    public void setMargin(Double margin) { this.margin = margin; }
    public Double getMaxAmountAllowed() { return maxAmountAllowed; }
    public void setMaxAmountAllowed(Double maxAmountAllowed) { this.maxAmountAllowed = maxAmountAllowed; }
    public Integer getMaxDurationAllowed() { return maxDurationAllowed; }
    public void setMaxDurationAllowed(Integer maxDurationAllowed) { this.maxDurationAllowed = maxDurationAllowed; }
    public boolean isShowVehicle() { return showVehicle; }
    public void setShowVehicle(boolean showVehicle) { this.showVehicle = showVehicle; }
    public boolean isShowProperty() { return showProperty; }
    public void setShowProperty(boolean showProperty) { this.showProperty = showProperty; }
    public String getCatalogMaxAmount() { return catalogMaxAmount; }
    public void setCatalogMaxAmount(String catalogMaxAmount) { this.catalogMaxAmount = catalogMaxAmount; }
    public String getCatalogDuration() { return catalogDuration; }
    public void setCatalogDuration(String catalogDuration) { this.catalogDuration = catalogDuration; }
    public List<String> getFeatures() { return features; }
    public void setFeatures(List<String> features) { this.features = features; }
    public String getDescription() { return description; }
    public void setDescription(String description) { this.description = description; }
    public String getLimitsText() { return limitsText; }
    public void setLimitsText(String limitsText) { this.limitsText = limitsText; }
    public String getDurationText() { return durationText; }
    public void setDurationText(String durationText) { this.durationText = durationText; }
    public String getInterestRateText() { return interestRateText; }
    public void setInterestRateText(String interestRateText) { this.interestRateText = interestRateText; }
    public String getPartners() { return partners; }
    public void setPartners(String partners) { this.partners = partners; }
    public List<String> getRequirements() { return requirements; }
    public void setRequirements(List<String> requirements) { this.requirements = requirements; }
}
