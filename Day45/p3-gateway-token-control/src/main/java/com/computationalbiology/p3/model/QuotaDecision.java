package com.computationalbiology.p3.model;

public record QuotaDecision(
        boolean allowed,
        String reason,
        long reservedTokens
) {}