package com.example.demo.dto;

import com.fasterxml.jackson.annotation.JsonIgnoreProperties;
import com.fasterxml.jackson.annotation.JsonProperty;

import java.util.Map;

//переписала на record
@JsonIgnoreProperties(ignoreUnknown = true)
public record FboPosting(
        @JsonProperty("posting_number") String postingNumber,
        String status,
        Map<String, Object> customer
) {}