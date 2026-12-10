package com.example.demo.controller;

import com.example.demo.dto.FboRequest;
import com.example.demo.dto.FboResponse;
import com.example.demo.dto.FboStatus;
import com.example.demo.services.FboService;

import lombok.RequiredArgsConstructor;
import org.springframework.format.annotation.DateTimeFormat;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;

import org.springframework.web.bind.annotation.*;
import org.springframework.web.server.ResponseStatusException;

import java.time.LocalDate;
import java.time.temporal.ChronoUnit;

@RestController
@RequestMapping("/fbo")
@RequiredArgsConstructor

public class FboController {

    private final FboService fboService;


    @GetMapping(value = "/postings", produces = MediaType.APPLICATION_JSON_VALUE)
    public ResponseEntity<FboResponse> getFboPostings(
            @RequestParam @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate periodFrom,
            @RequestParam @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate periodTo,
            @RequestParam(required = false) String statusFilter,
            @RequestHeader("Client-Id")  String clientId,
            @RequestHeader("Api-Key") String apiKey) {

        if (clientId == null || clientId.isBlank()) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Client-Id обязателен");
        }
        if (apiKey == null || apiKey.isBlank()) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Api-Key обязателен");
        }

        if (periodFrom.isAfter(periodTo)) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "Начало периода позже окончания");
        }
        if (ChronoUnit.DAYS.between(periodFrom, periodTo) > 30) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "Период не может превышать 30 дней");
        }

        FboStatus status = FboStatus.from(statusFilter);
        FboRequest request = new FboRequest(periodFrom, periodTo, status);
        FboResponse response = fboService.getPostings(request, clientId, apiKey);
        return ResponseEntity.ok(response);
    }


}