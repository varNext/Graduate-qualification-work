package com.example.demo.services;

import com.example.demo.dto.FboPosting;
import com.example.demo.dto.FboRequest;
import com.example.demo.dto.FboResponse;
import com.example.demo.dto.FboTransformer;
import io.github.resilience4j.retry.annotation.Retry;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;

import java.time.Duration;
import java.time.Instant;
import java.time.OffsetDateTime;
import java.util.*;

@Slf4j
@Service
@RequiredArgsConstructor
public class FboService {

    private final OzonApiClient apiClient;
    private final FboTransformer transformer;

    // Rate Limit: 500 мс
    private static final long MIN_INTERVAL_MS = 500;
    private Instant lastRequestTime = Instant.MIN;

    @Retry(name = "ozonApi", fallbackMethod = "fallbackGetPostings")
    public FboResponse getPostings(FboRequest request, String clientId, String apiKey) {
        String requestId = UUID.randomUUID().toString().substring(0, 8);

        log.info("[{}] FBO request: {} - {}", requestId, request.periodFrom(), request.periodTo());

        validatePeriod(request);

        List<FboPosting> allPostings = new ArrayList<>();
        int offset = 0;
        int limit = 1000;
        boolean hasMore = true;

        while (hasMore) {
            // 1. Rate Limiting
            applyRateLimit();

            // 2. Выполнение запроса
            Map<String, Object> response = apiClient.getFboPostings(
                    clientId, apiKey, request.periodFrom(), request.periodTo(),
                    request.statusFilter(), offset, limit
            );

            // Парсинг ответа
            List<FboPosting> postings = extractPostings(response);
            if (postings.isEmpty()) break;

            // 3. Маппинг
            List<FboPosting> transformed = transformer.transformBatch(postings);
            allPostings.addAll(transformed);

            hasMore = postings.size() >= limit;
            offset += limit;
        }

        // Формирование ответа
        return FboResponse.builder()
                .success(true)
                .message("FBO данные успешно получены")
                .timestamp(OffsetDateTime.now().toString())
                .serviceType("FBO")
                .performance(FboResponse.Performance.builder()
                        .moduleExecutionTimeSeconds(0)
                        .apiExecutionTimeSeconds(0)
                        .transformationTimeSeconds(0)
                        .totalApiCalls(0)
                        .build())
                .data(FboResponse.DataPayload.builder()
                        .postings(allPostings)
                        .stats(Map.of(
                                "всего_получено", allPostings.size(),
                                "достигнут_лимит", false
                        ))
                        .build())
                .metadata(Map.of("request_id", requestId))
                .errors(Collections.emptyList())
                .build();
    }

    private void validatePeriod(FboRequest request) {
        OffsetDateTime from = OffsetDateTime.parse(request.periodFrom());
        OffsetDateTime to = OffsetDateTime.parse(request.periodTo());

        if (from.isAfter(to)) {
            throw new IllegalArgumentException("Начало периода позже окончания");
        }
        if (Duration.between(from, to).toDays() > 30) {
            throw new IllegalArgumentException("Период не может превышать 30 дней");
        }
    }

    private void applyRateLimit() {
        Instant now = Instant.now();
        long elapsed = Duration.between(lastRequestTime, now).toMillis();
        if (elapsed < MIN_INTERVAL_MS && lastRequestTime != Instant.MIN) {
            try {
                Thread.sleep(MIN_INTERVAL_MS - elapsed);
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
            }
        }
        lastRequestTime = Instant.now();
    }

    private List<FboPosting> extractPostings(Map<String, Object> response) {
        Object result = response.get("result");
        if (result instanceof List<?> list) {

        }
        return new ArrayList<>();
    }

    public FboResponse fallbackGetPostings(FboRequest request, String clientId, String apiKey, Exception ex) {
        log.error("FBO critical error: {}", ex.getMessage(), ex);
        return FboResponse.builder()
                .success(false)
                .message("FBO processing error")
                .timestamp(OffsetDateTime.now().toString())
                .serviceType("FBO")
                .errors(List.of(Map.of("message", ex.getMessage(), "type", "critical")))
                .build();
    }
}