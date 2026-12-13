
package com.computationalbiology.p3.config;

import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.web.reactive.function.client.WebClient;

@Configuration
public class WebClientConfig {

    @Bean
    @Qualifier("p1WebClient")
    public WebClient p1WebClient(BackendProperties properties) {

        return WebClient.builder()
                .baseUrl(properties.p1BaseUrl())
                .build();
    }

    @Bean
    @Qualifier("p2WebClient")
    public WebClient p2WebClient(BackendProperties properties) {

        return WebClient.builder()
                .baseUrl(properties.p2BaseUrl())
                .build();
    }
}
