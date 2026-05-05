package com.attijari.tijapi.dto;

import java.math.BigDecimal;

public record UserAccountDto(
        Long userId,
        String userName,
        BigDecimal balance
) {}
