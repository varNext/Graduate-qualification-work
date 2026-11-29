package com.example.demo.services; // Убедитесь, что пакет совпадает с вашим

import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.core.ParameterizedTypeReference;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestClient;

import java.util.HashMap;
import java.util.Map;

@Component
public class OzonApiClient {

    private static final String BASE_URL = "https://api-seller.ozon.ru";
    private final RestClient restClient;

    @Autowired
    public OzonApiClient(RestClient.Builder builder) {
        this.restClient = builder.baseUrl(BASE_URL).build();
    }

    public Map<String, Object> getFboPostings(
            String clientId, String apiKey,
            String periodFrom, String periodTo,
            String statusFilter, int offset, int limit) {

        Map<String, Object> filter = new HashMap<>();
        filter.put("since", periodFrom);
        filter.put("to", periodTo);
        if (statusFilter != null && !statusFilter.isBlank()) {
            filter.put("status", statusFilter);
        }

        Map<String, Object> with = Map.of(
                "analytics_data", true,
                "financial_data", true,
                "barcodes", true
        );

        Map<String, Object> payload = Map.of(
                "dir", "ASC",
                "filter", filter,
                "limit", limit,
                "offset", offset,
                "with", with
        );

        return restClient.post()
                .uri("/v2/posting/fbo/list")
                .header("Client-Id", clientId)
                .header("Api-Key", apiKey)
                .header("Content-Type", "application/json")
                .body(payload)
                .retrieve()
                .body(new ParameterizedTypeReference<>() {
                });
    }
}