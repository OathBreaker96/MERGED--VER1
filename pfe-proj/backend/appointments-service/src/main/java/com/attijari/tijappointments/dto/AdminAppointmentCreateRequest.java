package com.attijari.tijappointments.dto;

import jakarta.validation.constraints.NotNull;

public record AdminAppointmentCreateRequest(
        @NotNull Long userId,
        Long serviceId,
        Long branchId,
        @NotNull String date,
        @NotNull String time
) {}
