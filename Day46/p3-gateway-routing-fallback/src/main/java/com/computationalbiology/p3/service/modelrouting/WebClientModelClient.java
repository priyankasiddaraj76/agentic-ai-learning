package com.biology.gateway.service.modelrouting;

import com.biology.gateway.config.ModelProperties;

import org.springframework.http.MediaType;
import org.springframework.stereotype.Component;
import org.springframework.web.reactive.function.client.WebClient;

import reactor.core.publisher.Mono;

import java.util.Map;

@Component
public class WebClientModelClient implements ModelClient {

    private final WebClient webClient;
    private final ModelProperties properties;

    public WebClientModelClient(ModelProperties properties) {
        this.properties = properties;
        this.webClient = WebClient.builder().build();
    }

    @Override
    public Mono<String> generate(
            String modelKey,
            String prompt) {

        ModelProperties.ModelEndpoint endpoint =
                properties.getEndpoints().get(modelKey);

        if (endpoint == null) {
            return Mono.error(
                    new IllegalArgumentException(
                            "Unknown model: " + modelKey
                    )
            );
        }

        return webClient.post()
                .uri(endpoint.getUrl())
                .contentType(MediaType.APPLICATION_JSON)
                .headers(headers -> {
                    if (endpoint.getApiKey() != null
                            && !endpoint.getApiKey().isBlank()) {
                        headers.setBearerAuth(endpoint.getApiKey());
                    }
                })
                .bodyValue(Map.of(
                        "model", endpoint.getModel(),
                        "prompt", prompt
                ))
                .retrieve()
                .bodyToMono(Map.class)
                .map(response -> {
                    Object output = response.get("output");

                    if (output == null) {
                        throw new IllegalStateException(
                                "Model response does not contain output"
                        );
                    }

                    return output.toString();
                });
    }
}