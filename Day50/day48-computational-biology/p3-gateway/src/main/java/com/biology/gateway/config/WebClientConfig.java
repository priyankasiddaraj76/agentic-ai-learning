package com.biology.gateway.config;

import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.web.reactive.function.client.WebClient;

@Configuration
public class WebClientConfig {

    @Bean
    WebClient p1WebClient(WebClient.Builder builder, BackendProperties properties) {
        return builder.clone().baseUrl(properties.p1().baseUrl()).build();
    }

    @Bean
    WebClient p2WebClient(WebClient.Builder builder, BackendProperties properties) {
        return builder.clone().baseUrl(properties.p2().baseUrl()).build();
    }
}
