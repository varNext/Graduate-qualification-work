package com.example.demo.dto;

import com.fasterxml.jackson.annotation.JsonFormat;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Pattern;

import java.time.LocalDate;


public record FboRequest(
        @NotNull(message = "Начало периода обязательно")
        @JsonFormat(pattern = "yyyy-MM-dd")
        LocalDate periodFrom,

        @NotNull(message = "Конец периода обязателен")
        @JsonFormat(pattern = "yyyy-MM-dd")
        LocalDate periodTo,

        FboStatus statusFilter
) {}
