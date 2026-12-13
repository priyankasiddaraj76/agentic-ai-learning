
package com.computationalbiology.p3.service;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.web.server.ResponseStatusException;

import java.util.Map;
import java.util.Set;

@Service
public class GuardrailService {

    private static final Set<String> SENSITIVE_KEYS = Set.of(
            "api_key",
            "password",
            "database_url",
            "writer_database_url",
            "authorization"
    );

    @Value("${p3.guardrails.max-input-length:20000}")
    private int maxInputLength;

    public void validate(Map<String, Object> request) {

        if (request == null || request.isEmpty()) {
            throw new ResponseStatusException(
                    HttpStatus.BAD_REQUEST,
                    "Request body cannot be empty"
            );
        }

        for (String key : request.keySet()) {
            if (SENSITIVE_KEYS.contains(key.toLowerCase())) {
                throw new ResponseStatusException(
                        HttpStatus.BAD_REQUEST,
                        "Sensitive fields are not accepted"
                );
            }
        }

        Object question = request.get("question");
        Object observations = request.get("observations");

        validateText(question, "question");
        validateText(observations, "observations");
    }

    private void validateText(Object value, String field) {

        if (value == null) {
            return;
        }

        if (!(value instanceof String text)) {
            throw new ResponseStatusException(
                    HttpStatus.BAD_REQUEST,
                    field + " must be a string"
            );
        }

        if (text.length() > maxInputLength) {
            throw new ResponseStatusException(
                    HttpStatus.PAYLOAD_TOO_LARGE,
                    field + " exceeds the maximum allowed length"
            );
        }

        if (text.indexOf('\0') >= 0) {
            throw new ResponseStatusException(
                    HttpStatus.BAD_REQUEST,
                    field + " contains an invalid character"
            );
        }
    }
}
