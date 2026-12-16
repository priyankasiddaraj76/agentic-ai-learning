package com.biology.gateway.service;

import com.biology.gateway.config.BackendProperties;
import org.springframework.core.ParameterizedTypeReference;
import org.springframework.http.MediaType;
import org.springframework.http.codec.ServerSentEvent;
import org.springframework.stereotype.Service;
import org.springframework.web.reactive.function.client.WebClient;
import reactor.core.publisher.Flux;

import java.util.Map;

@Service
public class BackendRoutingService {
    private static final ParameterizedTypeReference<ServerSentEvent<String>> SSE_TYPE =
        new ParameterizedTypeReference<>() {};

    private final WebClient p1;
    private final WebClient p2;
    private final BackendProperties properties;

    public BackendRoutingService(
            WebClient p1WebClient,
            WebClient p2WebClient,
            BackendProperties properties) {
        this.p1 = p1WebClient;
        this.p2 = p2WebClient;
        this.properties = properties;
    }

    public Flux<ServerSentEvent<String>> askP1(Map<String, Object> request) {
        return forward(p1, properties.p1().streamPath(), request);
    }

    public Flux<ServerSentEvent<String>> investigateP2(Map<String, Object> request) {
        return forward(p2, properties.p2().streamPath(), request);
    }

    private Flux<ServerSentEvent<String>> forward(
            WebClient client, String path, Map<String, Object> request) {
        return client.post()
            .uri(path)
            .contentType(MediaType.APPLICATION_JSON)
            .accept(MediaType.TEXT_EVENT_STREAM)
            .bodyValue(request)
            .retrieve()
            .bodyToFlux(SSE_TYPE)
            .map(event -> {
                ServerSentEvent.Builder<String> builder =
                    ServerSentEvent.<String>builder(event.data());
                if (event.id() != null) builder.id(event.id());
                if (event.event() != null) builder.event(event.event());
                if (event.retry() != null) builder.retry(event.retry());
                return builder.build();
            });
    }
}
