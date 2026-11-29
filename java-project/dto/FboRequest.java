package com.example.demo.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Pattern;

public record FboRequest(
        @NotBlank(message = "Начало периода")
        @Pattern(regexp = "^\\d{4}-\\d{2}-\\d{2}.*", message = "Неверный формат даты")
        String periodFrom,

        @NotBlank(message = "Конец периода")
        @Pattern(regexp = "^\\d{4}-\\d{2}-\\d{2}.*", message = "Неверный формат даты")
        String periodTo,

        String statusFilter
) {
}