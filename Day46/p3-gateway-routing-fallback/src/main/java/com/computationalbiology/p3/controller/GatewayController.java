
package com.computationalbiology.p3.controller;

import com.computationalbiology.p3.service.AuditService;
import com.computationalbiology.p3.service.GuardrailService;
import com.computationalbiology.p3.service.RedisQuotaService;
import com.computationalbiology.p3.service.SseProxyService;
import com.computationalbiology.p3.service.TokenEstimator;
import com.computationalbiology.p3.model.QuotaReservation;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.http.codec.ServerSentEvent;
import org.springframework.security.oauth2.server.resource.authentication.JwtAuthenticationToken;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.server.ResponseStatusException;
import reactor.core.publisher.Flux;
import reactor.core.publisher.Mono;

import java.util.Map;
import java.util.UUID;
import java.util.concurrent.atomic.AtomicLong;

@RestController
@RequestMapping("/api/v1")
public class GatewayController {

    private final SseProxyService proxyService;
    private final GuardrailService guardrailService;
    private final RedisQuotaService quotaService;
    private final TokenEstimator tokenEstimator;
    private final AuditService auditService;

    public GatewayController(
            SseProxyService proxyService,
            GuardrailService guardrailService,
            RedisQuotaService quotaService,
            TokenEstimator tokenEstimator,
            AuditService auditService) {

        this.proxyService = proxyService;
        this.guardrailService = guardrailService;
        this.quotaService = quotaService;
        this.tokenEstimator = tokenEstimator;
        this.auditService = auditService;
    }

    @PostMapping(
            value = "/p1/ask/stream",
            produces = MediaType.TEXT_EVENT_STREAM_VALUE
    )
    public Flux<ServerSentEvent<String>> streamP1(
            @RequestBody Map<String, Object> request,
            JwtAuthenticationToken authentication) {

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
            JwtAuthenticationToken authentication) {

        return invoke(
                request,
                authentication,
                "P2",
                proxyService::streamP2
        );
    }

    private Flux<ServerSentEvent<String>> invoke(
            Map<String, Object> request,
            JwtAuthenticationToken authentication,
            String route,
            ProxyFunction proxyFunction) {

        String userId = authentication.getToken().getSubject();
        String teamId = authentication.getToken()
                .getClaimAsString("team_id");

        if (userId == null || userId.isBlank()) {
            throw new ResponseStatusException(
                    HttpStatus.FORBIDDEN,
                    "JWT subject is required for quota enforcement."
            );
        }

        if (teamId == null || teamId.isBlank()) {
            throw new ResponseStatusException(
                    HttpStatus.FORBIDDEN,
                    "JWT team_id claim is required for quota enforcement."
            );
        }

        UUID requestId = UUID.randomUUID();

        guardrailService.validate(request);
        String inputText = request.toString();
        long reservedTokens = tokenEstimator.estimate(inputText);

        return quotaService.reserve(
                        userId,
                        teamId,
                        reservedTokens
                )
                .flatMapMany(reservation -> {
                    AtomicLong outputCharacters = new AtomicLong();

                    Flux<ServerSentEvent<String>> upstream =
                            auditService.record(
                                            requestId,
                                            userId,
                                            route,
                                            "STARTED"
                                    )
                                    .thenMany(
                                            proxyFunction.apply(
                                                    request,
                                                    requestId
                                            )
                                    )
                                    .doOnNext(event -> {
                                        if (event.data() != null) {
                                            outputCharacters.addAndGet(
                                                    event.data().length()
                                            );
                                        }
                                    });

                    return Flux.usingWhen(
                            Mono.just(reservation),
                            ignored -> upstream,
                            current -> finishRequest(
                                    current,
                                    inputText,
                                    outputCharacters,
                                    requestId,
                                    userId,
                                    route,
                                    "COMPLETED"
                            ),
                            (current, error) -> finishRequest(
                                    current,
                                    inputText,
                                    outputCharacters,
                                    requestId,
                                    userId,
                                    route,
                                    "FAILED"
                            ),
                            current -> finishRequest(
                                    current,
                                    inputText,
                                    outputCharacters,
                                    requestId,
                                    userId,
                                    route,
                                    "CANCELLED"
                            )
                    );
                });
    }

    private Mono<Void> finishRequest(
            QuotaReservation reservation,
            String inputText,
            AtomicLong outputCharacters,
            UUID requestId,
            String userId,
            String route,
            String outcome) {

        long estimatedUsage =
                tokenEstimator.estimateInputTokens(inputText)
                        + tokenEstimator.estimateOutputTokens(
                                outputCharacters.get()
                        );

        return quotaService.reconcile(reservation, estimatedUsage)
                .then(auditService.record(
                        requestId,
                        userId,
                        route,
                        outcome
                ));
    }

    @FunctionalInterface
    private interface ProxyFunction {
        Flux<ServerSentEvent<String>> apply(
                Map<String, Object> request,
                UUID requestId
        );
    }
}
