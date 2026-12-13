package com.computationalbiology.p3.controller;

import com.computationalbiology.p3.service.QuotaExceededException;

import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;

import java.util.Map;

@RestControllerAdvice
public class QuotaExceptionHandler {

    @ExceptionHandler(QuotaExceededException.class)
    public ResponseEntity<Map<String, String>> handleQuotaExceeded(
            QuotaExceededException exception) {

        return ResponseEntity
                .status(HttpStatus.TOO_MANY_REQUESTS)
                .header(
                        "Retry-After",
                        String.valueOf(exception.retryAfterSeconds())
                )
                .body(Map.of(
                        "error", "QUOTA_EXCEEDED",
                        "message", exception.getMessage()
                ));
    }
}