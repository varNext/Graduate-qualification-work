package com.example.demo.dto;

import com.fasterxml.jackson.annotation.JsonProperty;
import lombok.Builder;
import lombok.Data;

import java.util.List;
import java.util.Map;

@Data
@Builder
public class FboResponse {
    private boolean success;
    private String message;
    private String timestamp;

    @JsonProperty("service_type")
    private String serviceType;

    private Performance performance;

    private DataPayload data;
    private Map<String, Object> metadata;
    private List<Map<String, Object>> errors;

    @Data
    @Builder
    public static class Performance {
        @JsonProperty("module_execution_time_seconds")
        private double moduleExecutionTimeSeconds;
        @JsonProperty("api_execution_time_seconds")
        private double apiExecutionTimeSeconds;
        @JsonProperty("transformation_time_seconds")
        private double transformationTimeSeconds;
        @JsonProperty("total_api_calls")
        private int totalApiCalls;
    }

    @Data
    @Builder
    public static class DataPayload {
        @JsonProperty("отправления")
        private List<FboPosting> postings;
        @JsonProperty("статистика")
        private Map<String, Object> stats;
    }
}