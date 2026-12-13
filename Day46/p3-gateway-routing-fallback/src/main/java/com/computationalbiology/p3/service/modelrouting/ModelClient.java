package com.biology.gateway.service.modelrouting;

import reactor.core.publisher.Mono;

public interface ModelClient {

    Mono<String> generate(
            String modelKey,
            String prompt
    );
}