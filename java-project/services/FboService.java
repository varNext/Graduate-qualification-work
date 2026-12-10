package com.example.demo.services;

import com.example.demo.dto.FboPosting;
import com.example.demo.dto.FboRequest;
import com.example.demo.dto.FboResponse;
import com.fasterxml.jackson.databind.ObjectMapper;
import io.github.resilience4j.ratelimiter.RateLimiter;
import io.github.resilience4j.ratelimiter.RateLimiterConfig;
import io.github.resilience4j.retry.annotation.Retry;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.web.server.ResponseStatusException;

import java.time.Duration;
import java.time.OffsetDateTime;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.UUID;

@Slf4j
@Service
@RequiredArgsConstructor
public class FboService {

    private final OzonApiClient apiClient;
    private final ObjectMapper objectMapper;

    private static final int LIMIT = 1000;
    private static final int MAX_DAYS = 30;

    private final RateLimiter rateLimiter = RateLimiter.of("ozonApi",
            RateLimiterConfig.custom()
                    .limitRefreshPeriod(Duration.ofMillis(500))
                    .limitForPeriod(1)
                    .build());

    @Retry(
            name = "ozonApi",
            fallbackMethod = "fallbackGetPostings"
           //ignoreExceptions = {ResponseStatusException.class}
    )
    public FboResponse getPostings(FboRequest request, String clientId, String apiKey) {
       // validatePeriod(request);

        List<FboPosting> allPostings = new ArrayList<>();
        int offset = 0;
        boolean hasMore = true;

        while (hasMore) {
            rateLimiter.acquirePermission();

            Map<String, Object> response = apiClient.getFboPostings(
                    clientId, apiKey,
                    request.periodFrom(), request.periodTo(),
                    request.statusFilter() != null ? request.statusFilter().getValue() : null,
                    offset, LIMIT
            );

            List<FboPosting> postings = extractPostings(response);
            if (postings.isEmpty()) break;

            allPostings.addAll(postings);

            hasMore = Boolean.TRUE.equals(response.get("has_more"));
            offset += LIMIT;
        }

        return new FboResponse(
                true,
                "FBO данные успешно получены",
                OffsetDateTime.now().toString(),
                "FBO",
                UUID.randomUUID().toString().substring(0, 8),
                allPostings.size(),
                allPostings
        );
    }


    private List<FboPosting> extractPostings(Map<String, Object> response) {
        Object result = response.get("result");
        if (!(result instanceof List<?> list)) return List.of();
        return list.stream()
                .filter(Map.class::isInstance)
                .map(m -> objectMapper.convertValue(m, FboPosting.class))
                .toList();
    }

    public FboResponse fallbackGetPostings(FboRequest request, String clientId,
                                           String apiKey, Exception ex) {
        log.error("FBO  error", ex);
        throw new ResponseStatusException(HttpStatus.BAD_GATEWAY,
                "Ozon API temporary unavailable");
    }
}