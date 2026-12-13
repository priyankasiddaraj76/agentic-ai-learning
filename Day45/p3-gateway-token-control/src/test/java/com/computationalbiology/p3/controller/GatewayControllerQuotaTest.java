package com.computationalbiology.p3.controller;

import com.computationalbiology.p3.model.QuotaReservation;
import com.computationalbiology.p3.service.AuditService;
import com.computationalbiology.p3.service.GuardrailService;
import com.computationalbiology.p3.service.RedisQuotaService;
import com.computationalbiology.p3.service.SseProxyService;
import com.computationalbiology.p3.service.TokenEstimator;

import org.junit.jupiter.api.Test;
import org.springframework.http.codec.ServerSentEvent;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.security.oauth2.server.resource.authentication.JwtAuthenticationToken;
import org.springframework.web.server.ResponseStatusException;

import reactor.core.publisher.Flux;
import reactor.core.publisher.Mono;
import reactor.test.StepVerifier;

import java.time.Instant;
import java.util.Map;
import java.util.UUID;

import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyLong;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

class GatewayControllerQuotaTest {

    @Test
    void reservesQuotaBeforeStreamingAndReconcilesOnCompletion() {
        SseProxyService proxyService = mock(SseProxyService.class);
        GuardrailService guardrailService = mock(GuardrailService.class);
        RedisQuotaService quotaService = mock(RedisQuotaService.class);
        TokenEstimator tokenEstimator = mock(TokenEstimator.class);
        AuditService auditService = mock(AuditService.class);

        GatewayController controller = new GatewayController(
                proxyService,
                guardrailService,
                quotaService,
                tokenEstimator,
                auditService
        );

        Map<String, Object> request = Map.of("question", "abc");
        QuotaReservation reservation = new QuotaReservation(
                "user-1",
                "team-1",
                2001,
                "user-token-key",
                "team-token-key"
        );
        when(tokenEstimator.estimate(anyString())).thenReturn(2001L);
        when(tokenEstimator.estimateInputTokens(anyString())).thenReturn(1L);
        when(tokenEstimator.estimateOutputTokens(6)).thenReturn(2L);
        when(quotaService.reserve("user-1", "team-1", 2001))
                .thenReturn(Mono.just(reservation));
        when(auditService.record(
                any(UUID.class),
                eq("user-1"),
                eq("P1"),
                anyString()
        )).thenReturn(Mono.empty());
        when(proxyService.streamP1(eq(request), any(UUID.class)))
                .thenReturn(Flux.just(
                        ServerSentEvent.<String>builder()
                                .data("answer")
                                .build()
                ));
        when(quotaService.reconcile(eq(reservation), eq(3L)))
                .thenReturn(Mono.empty());

        StepVerifier.create(
                        controller.streamP1(request, authentication())
                )
                .expectNextMatches(event ->
                        "answer".equals(event.data())
                )
                .verifyComplete();

        verify(guardrailService).validate(request);
        verify(quotaService).reserve("user-1", "team-1", 2001);
        verify(quotaService).reconcile(reservation, 3L);
        verify(auditService).record(
                any(UUID.class),
                eq("user-1"),
                eq("P1"),
                eq("COMPLETED")
        );
    }

    @Test
    void rejectsStreamingWithoutTeamClaimBeforeQuotaReservation() {
        RedisQuotaService quotaService = mock(RedisQuotaService.class);
        GatewayController controller = new GatewayController(
                mock(SseProxyService.class),
                mock(GuardrailService.class),
                quotaService,
                mock(TokenEstimator.class),
                mock(AuditService.class)
        );

        ResponseStatusException exception = assertThrows(
                ResponseStatusException.class,
                () -> controller.streamP1(
                        Map.of("question", "abc"),
                        authenticationWithoutTeam()
                )
        );

        org.junit.jupiter.api.Assertions.assertEquals(
                403,
                exception.getStatusCode().value()
        );
        verify(quotaService, never()).reserve(
                anyString(),
                anyString(),
                anyLong()
        );
    }

    private static JwtAuthenticationToken authentication() {
        Jwt jwt = baseJwt()
                .claim("team_id", "team-1")
                .build();
        return new JwtAuthenticationToken(jwt);
    }

    private static JwtAuthenticationToken authenticationWithoutTeam() {
        return new JwtAuthenticationToken(baseJwt().build());
    }

    private static Jwt.Builder baseJwt() {
        return Jwt.withTokenValue("test-token")
                .header("alg", "none")
                .subject("user-1")
                .issuedAt(Instant.now())
                .expiresAt(Instant.now().plusSeconds(300));
    }
}
