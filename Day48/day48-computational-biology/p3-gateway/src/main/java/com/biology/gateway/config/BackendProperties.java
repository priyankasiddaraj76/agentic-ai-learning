package com.biology.gateway.config;

import org.springframework.boot.context.properties.ConfigurationProperties;

@ConfigurationProperties(prefix = "p3.backends")
public record BackendProperties(Backend p1, Backend p2) {
    public record Backend(String baseUrl, String streamPath) {}
}
