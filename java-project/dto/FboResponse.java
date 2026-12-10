package com.example.demo.dto;

import com.fasterxml.jackson.annotation.JsonInclude;
import com.fasterxml.jackson.annotation.JsonProperty;

import java.util.List;

@JsonInclude(JsonInclude.Include.NON_NULL)
public record FboResponse(
        boolean success,
        String message,
        String timestamp,
        @JsonProperty("service_type") String serviceType,
        @JsonProperty("request_id") String requestId,
        @JsonProperty("total_received") int totalReceived,

        @JsonInclude(JsonInclude.Include.ALWAYS)
        List<FboPosting> postings
) {
    public FboResponse {
        postings = postings == null ? List.of() : List.copyOf(postings);
    }
}