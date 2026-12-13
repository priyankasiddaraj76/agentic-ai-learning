package com.computationalbiology.p3.model;

public record QuotaReservation(
        String userId,
        String teamId,
        long reservedTokens,
        String userTokenKey,
        String teamTokenKey
) {}