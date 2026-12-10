package com.example.demo.dto;

import com.fasterxml.jackson.annotation.JsonCreator;
import lombok.Getter;
import org.springframework.http.HttpStatus;
import org.springframework.web.server.ResponseStatusException;

import java.util.Arrays;

@Getter
public enum FboStatus {
    AWAITING_PACKAGING("awaiting_packaging"),
    AWAITING_DELIVER("awaiting_deliver"),
    DELIVERING("delivering"),
    DELIVERED("delivered");

    private final String value;
    FboStatus(String value) { this.value = value; }

    @JsonCreator
    public static FboStatus from(String v) {
        if (v == null || v.isBlank()) return null;
        return Arrays.stream(values())
                .filter(s -> s.value.equals(v))
                .findFirst()
                .orElseThrow(() -> new ResponseStatusException(HttpStatus.BAD_REQUEST,
                        "Недопустимый статус: " + v));
    }

}
