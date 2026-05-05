package com.attijari.tijapi.entity;

import jakarta.persistence.*;

import java.math.BigDecimal;

@Entity
@Table(name = "cards", uniqueConstraints = {
        @UniqueConstraint(columnNames = {"last4", "expiry"})
})
public class Card {

    @Id
    @GeneratedValue(strategy = GenerationType.SEQUENCE, generator = "cards_seq")
    @SequenceGenerator(name = "cards_seq", sequenceName = "cards_seq", allocationSize = 1)
    private Long id;

    @Column(name = "user_id", nullable = false)
    private Long userId;

    @Column(name = "card_type", nullable = false, length = 20)
    private String type = "physical";

    @Column(name = "last4", nullable = false, length = 4)
    private String last4;

    @Column(name = "expiry", nullable = false, length = 5)
    private String expiry;

    @Column(name = "card_status", nullable = false, length = 20)
    private String status = "active";

    @Column(name = "balance_or_limit", precision = 19, scale = 2)
    private BigDecimal balanceOrLimit;

    public Long getId() {
        return id;
    }

    public void setId(Long id) {
        this.id = id;
    }

    public Long getUserId() {
        return userId;
    }

    public void setUserId(Long userId) {
        this.userId = userId;
    }

    public String getType() {
        return type;
    }

    public void setType(String type) {
        this.type = type;
    }

    public String getLast4() {
        return last4;
    }

    public void setLast4(String last4) {
        this.last4 = last4;
    }

    public String getExpiry() {
        return expiry;
    }

    public void setExpiry(String expiry) {
        this.expiry = expiry;
    }

    public String getStatus() {
        return status;
    }

    public void setStatus(String status) {
        this.status = status;
    }

    public BigDecimal getBalanceOrLimit() {
        return balanceOrLimit;
    }

    public void setBalanceOrLimit(BigDecimal balanceOrLimit) {
        this.balanceOrLimit = balanceOrLimit;
    }
}
