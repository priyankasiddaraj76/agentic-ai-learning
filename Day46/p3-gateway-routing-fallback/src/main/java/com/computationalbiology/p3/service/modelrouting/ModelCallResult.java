package com.biology.gateway.service.modelrouting;

public record ModelCallResult(
        String output,
        String modelName,
        boolean fallbackUsed
) {}