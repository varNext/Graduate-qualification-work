package com.example.demo.dto;

import com.fasterxml.jackson.annotation.JsonInclude;
import java.util.List;

@JsonInclude(JsonInclude.Include.NON_NULL)
public record ErrorResponse(
        boolean success,
        String message,
        String timestamp,
        String requestId,
        List<ApiError> errors
) {
    public record ApiError(String type, String message) {}
}