package com.attijari.tijloans.dto;

import java.time.Instant;

public record LoanRequiredDocDto(
        Long id,
        String loanType,
        String docName,
        boolean isSystem,
        Instant createdAt
) {}
