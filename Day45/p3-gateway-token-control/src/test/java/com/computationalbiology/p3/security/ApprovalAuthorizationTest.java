
package com.computationalbiology.p3.security;

import com.computationalbiology.p3.controller.ApprovalController;
import com.computationalbiology.p3.service.ApprovalService;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.webflux.test.autoconfigure.WebFluxTest;
import org.springframework.context.annotation.Import;
import org.springframework.http.MediaType;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.security.oauth2.jwt.ReactiveJwtDecoder;
import org.springframework.test.web.reactive.server.WebTestClient;
import org.springframework.test.context.bean.override.mockito.MockitoBean;

import reactor.core.publisher.Mono;

import java.time.Instant;
import java.util.Map;

import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.when;

@WebFluxTest(
        controllers = ApprovalController.class,
        properties = {
                "JWT_ISSUER_URI=https://issuer.example.com",
                "JWT_AUDIENCE=p3-gateway"
        }
)
@Import(SecurityConfig.class)
class ApprovalAuthorizationTest {

    @Autowired
    private WebTestClient webTestClient;

    @MockitoBean
    private ApprovalService approvalService;

    @MockitoBean
    private ReactiveJwtDecoder jwtDecoder;

    private static final String REQUEST = """
        {
          "threadId": "biology-run-105",
          "decision": "approve",
          "comment": "QC evidence reviewed"
        }
        """;

    @Test
    void unauthenticatedUserShouldReceive401() {

        webTestClient.post()
                .uri("/api/v1/p2/approvals")
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue(REQUEST)
                .exchange()
                .expectStatus().isUnauthorized();
    }

    @Test
    void researcherShouldReceive403() {

        mockJwtWithRole("researcher");

        webTestClient.post()
                .uri("/api/v1/p2/approvals")
                .header("Authorization", "Bearer test-token")
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue(REQUEST)
                .exchange()
                .expectStatus().isForbidden();
    }

    @Test
    void approverShouldBeAllowed() {

        when(approvalService.submitDecision(
                eq("biology-run-105"),
                any(Map.class)
        )).thenReturn(Mono.just(Map.of(
                "status", "APPROVAL_RECEIVED"
        )));

        mockJwtWithRole("ops-approver");

        webTestClient.post()
                .uri("/api/v1/p2/approvals")
                .header("Authorization", "Bearer test-token")
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue(REQUEST)
                .exchange()
                .expectStatus().isOk()
                .expectBody()
                .jsonPath("$.status")
                .isEqualTo("APPROVAL_RECEIVED");
    }

    private void mockJwtWithRole(String role) {
        Jwt jwt = Jwt.withTokenValue("test-token")
                .header("alg", "none")
                .subject("reviewer-1")
                .issuedAt(Instant.now())
                .expiresAt(Instant.now().plusSeconds(300))
                .claim("roles", role)
                .build();

        when(jwtDecoder.decode("test-token"))
                .thenReturn(Mono.just(jwt));
    }
}
