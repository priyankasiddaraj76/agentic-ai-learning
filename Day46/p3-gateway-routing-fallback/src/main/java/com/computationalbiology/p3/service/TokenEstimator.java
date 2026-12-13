package com.computationalbiology.p3.service;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;

@Service
public class TokenEstimator {

    @Value("${p3.quota.estimated-input-tokens-per-character:0.25}")
    private double tokensPerCharacter;

    @Value("${p3.quota.max-output-tokens:2000}")
    private long maxOutputTokens;

    public long estimate(String text) {
        return estimateInputTokens(text) + maxOutputTokens;
    }

    public long estimateInputTokens(String text) {
        if (text == null || text.isBlank()) {
            return 0;
        }

        return (long) Math.ceil(text.length() * tokensPerCharacter);
    }

    public long estimateOutputTokens(long outputCharacters) {
        return (long) Math.ceil(
                Math.max(0, outputCharacters) * tokensPerCharacter
        );
    }
}