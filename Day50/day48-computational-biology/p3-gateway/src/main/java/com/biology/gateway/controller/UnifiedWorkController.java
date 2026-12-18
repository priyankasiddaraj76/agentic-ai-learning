package com.biology.gateway.controller;

import com.biology.gateway.service.BackendRoutingService;
import org.springframework.http.MediaType;
import org.springframework.http.codec.ServerSentEvent;
import org.springframework.web.bind.annotation.*;
import reactor.core.publisher.Flux;

import java.util.Map;

@RestController
@RequestMapping("/api/v1/work")
public class UnifiedWorkController {
    private final BackendRoutingService routing;

    public UnifiedWorkController(BackendRoutingService routing) {
        this.routing = routing;
    }

    @PostMapping(value = "/rag/stream", produces = MediaType.TEXT_EVENT_STREAM_VALUE)
    public Flux<ServerSentEvent<String>> rag(@RequestBody Map<String, Object> body) {
        return routing.askP1(body);
    }

    @PostMapping(value = "/exceptions/stream", produces = MediaType.TEXT_EVENT_STREAM_VALUE)
    public Flux<ServerSentEvent<String>> exceptions(@RequestBody Map<String, Object> body) {
        return routing.investigateP2(body);
    }
}
