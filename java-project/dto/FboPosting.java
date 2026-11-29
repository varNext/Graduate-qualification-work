package com.example.demo.dto;

import com.fasterxml.jackson.annotation.JsonProperty;
import lombok.Data;

import java.util.Map;

@Data
public class FboPosting {
    @JsonProperty("posting_number")
    private String postingNumber;

    private String status;

    @JsonProperty("customer")
    private Map<String, Object> customer;
}