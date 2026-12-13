
package com.computationalbiology.p3.controller;

import com.computationalbiology.p3.service.AuditService;
import com.computationalbiology.p3.service.GuardrailService;
import com.computationalbiology.p3.service.QuotaService;
import com.computationalbiology.p3.service.SseProxyService;
import org.springframework.http.MediaType;
import org.springframework.http.codec.ServerSentEvent;
import org.springframework.security.core.Authentication;
import org.springframework.web.bind.annotation.*;
import reactor.core.publisher.Flux;

import java.util.Map;
import java.util.UUID;

@RestController
@RequestMapping("/api/v1")
public class GatewayController {

    private final SseProxyService proxyService;
    private final GuardrailService guardrailService;
    private final QuotaService quotaService;
    private final AuditService auditService;

    public GatewayController(
            SseProxyService proxyService,
            GuardrailService guardrailService,
            QuotaService quotaService,
            AuditService auditService) {

        this.proxyService = proxyService;
        this.guardrailService = guardrailService;
        this.quotaService = quotaService;
        this.auditService = auditService;
    }

    @PostMapping(
            value = "/p1/ask/stream",
            produces = MediaType.TEXT_EVENT_STREAM_VALUE
    )
    public Flux<ServerSentEvent<String>> streamP1(
            @RequestBody Map<String, Object> request,
            Authentication authentication) {

        return invoke(
                request,
                authentication,
                "P1",
                proxyService::streamP1
        );
    }

    @PostMapping(
            value = "/p2/exceptions/stream",
            produces = MediaType.TEXT_EVENT_STREAM_VALUE
    )
    public Flux<ServerSentEvent<String>> streamP2(
            @RequestBody Map<String, Object> request,
            Authentication authentication) {

        return invoke(
                request,
                authentication,
                "P2",
                proxyService::streamP2
        );
    }

    private Flux<ServerSentEvent<String>> invoke(
            Map<String, Object> request,
            Authentication authentication,
            String route,
            ProxyFunction proxyFunction) {

        String userId = authentication == null
                ? "local-dev-user"
                : authentication.getName();

        UUID requestId = UUID.randomUUID();

        guardrailService.validate(request);
        quotaService.consume(userId);

        return auditService.record(
                        requestId, userId, route, "STARTED"
                )
                .thenMany(proxyFunction.apply(request, requestId))
                .doOnComplete(() ->
                        auditService.record(
                                requestId, userId, route, "COMPLETED"
                        ).subscribe()
                )
                .doOnError(error ->
                        auditService.record(
                                requestId, userId, route, "FAILED"
                        ).subscribe()
                )
                .doOnCancel(() ->
                        auditService.record(
                                requestId, userId, route, "CANCELLED"
                        ).subscribe()
                );
    }

    @FunctionalInterface
    private interface ProxyFunction {
        Flux<ServerSentEvent<String>> apply(
                Map<String, Object> request,
                UUID requestId
        );
    }
}
