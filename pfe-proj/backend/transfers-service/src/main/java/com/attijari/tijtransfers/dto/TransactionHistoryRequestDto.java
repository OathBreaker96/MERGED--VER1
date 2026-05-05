package com.attijari.tijtransfers.dto;

public record TransactionHistoryRequestDto(
        Long id,
        Long userId,
        String userName,
        String startDate,
        String endDate,
        String status,
        String createdAt
) {}
