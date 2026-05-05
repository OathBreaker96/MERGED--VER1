package com.attijari.tijapi.dto;

import java.math.BigDecimal;

public record CardDto(
        Long id,
        Long userId,
        String userName,
        String type,
        String last4,
        String expiry,
        String status,
        BigDecimal balanceOrLimit
) {}
