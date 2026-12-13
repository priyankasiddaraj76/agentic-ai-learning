package com.biology.gateway.model;

public record ModelResponse(
        String output,
        String selectedModel,
        boolean fallbackUsed
) {}