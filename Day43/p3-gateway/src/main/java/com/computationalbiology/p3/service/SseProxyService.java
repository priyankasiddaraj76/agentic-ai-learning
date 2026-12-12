
package com.computationalbiology.p3.service;

import com.computationalbiology.p3.config.BackendProperties;
import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.core.ParameterizedTypeReference;
import org.springframework.http.MediaType;
import org.springframework.http.codec.ServerSentEvent;
import org.springframework.stereotype.Service;
import org.springframework.web.reactive.function.client.WebClient;
import reactor.core.publisher.Flux;

import java.util.Map;
import java.util.UUID;

@Service
public class SseProxyService {

    private static final ParameterizedTypeReference<
            ServerSentEvent<String>> SSE_TYPE =
            new ParameterizedTypeReference<>() {};

    private final WebClient p1WebClient;
    private final WebClient p2WebClient;
    private final BackendProperties properties;

    public SseProxyService(
            @Qualifier("p1WebClient") WebClient p1WebClient,
            @Qualifier("p2WebClient") WebClient p2WebClient,
            BackendProperties properties) {

        this.p1WebClient = p1WebClient;
        this.p2WebClient = p2WebClient;
        this.properties = properties;
    }

    public Flux<ServerSentEvent<String>> streamP1(
            Map<String, Object> request,
            UUID requestId) {

        return proxy(
                p1WebClient,
                properties.p1AskPath(),
                request,
                requestId
        );
    }

    public Flux<ServerSentEvent<String>> streamP2(
            Map<String, Object> request,
            UUID requestId) {

        return proxy(
                p2WebClient,
                properties.p2StreamPath(),
                request,
                requestId
        );
    }

    private Flux<ServerSentEvent<String>> proxy(
            WebClient client,
            String path,
            Map<String, Object> request,
            UUID requestId) {

        return client.post()
                .uri(path)
                .contentType(MediaType.APPLICATION_JSON)
                .accept(MediaType.TEXT_EVENT_STREAM)
                .header("X-Request-ID", requestId.toString())
                .bodyValue(request)
                .retrieve()
                .bodyToFlux(SSE_TYPE);
    }
}
