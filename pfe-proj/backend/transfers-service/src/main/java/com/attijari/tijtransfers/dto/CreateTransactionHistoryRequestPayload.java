package com.attijari.tijtransfers.dto;

import jakarta.validation.constraints.NotNull;

public record CreateTransactionHistoryRequestPayload(
        @NotNull String startDate,
        @NotNull String endDate
) {}
