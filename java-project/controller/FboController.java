package com.example.demo.controller;

import com.example.demo.dto.FboRequest;
import com.example.demo.dto.FboResponse;
import com.example.demo.services.FboService;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

@RestController
@RequestMapping("/fbo")
@RequiredArgsConstructor
public class FboController {

    private final FboService fboService;

    @PostMapping("/postings")
    public ResponseEntity<FboResponse> getFboPostings(
            @RequestBody @Valid FboRequest request,
            @RequestHeader(value = "Client-Id", required = false) String clientId,
            @RequestHeader(value = "Api-Key", required = false) String apiKey) {

        if (clientId == null || apiKey == null) {
            throw new IllegalArgumentException("Укажите Client-Id и Api-Key в заголовках");
        }

        FboResponse response = fboService.getPostings(request, clientId, apiKey);
        return ResponseEntity.ok(response);
    }
}