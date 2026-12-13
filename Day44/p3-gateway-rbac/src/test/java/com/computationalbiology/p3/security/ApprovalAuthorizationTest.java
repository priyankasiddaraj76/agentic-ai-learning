
package com.computationalbiology.p3.security;

import com.computationalbiology.p3.controller.ApprovalController;
import com.computationalbiology.p3.service.ApprovalService;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.reactive.WebFluxTest;
import org.springframework.boot.test.mock.mockito.MockitoBean;
import org.springframework.context.annotation.Import;
import org.springframework.http.MediaType;
import org.springframework.security.core.authority.SimpleGrantedAuthority;
import org.springframework.security.test.web.reactive.server.SecurityMockServerConfigurers;
import org.springframework.test.web.reactive.server.WebTestClient;

import reactor.core.publisher.Mono;

import java.util.Map;

import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.when;

@WebFluxTest(controllers = ApprovalController.class)
@Import(SecurityConfig.class)
class ApprovalAuthorizationTest {

    @Autowired
    private WebTestClient webTestClient;

    @MockitoBean
    private ApprovalService approvalService;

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

        webTestClient
                .mutateWith(
                        SecurityMockServerConfigurers.mockJwt()
                                .authorities(
                                        new SimpleGrantedAuthority(
                                                "ROLE_researcher"
                                        )
                                )
                )
                .post()
                .uri("/api/v1/p2/approvals")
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

        webTestClient
                .mutateWith(
                        SecurityMockServerConfigurers.mockJwt()
                                .authorities(
                                        new SimpleGrantedAuthority(
                                                "ROLE_ops-approver"
                                        )
                                )
                )
                .post()
                .uri("/api/v1/p2/approvals")
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue(REQUEST)
                .exchange()
                .expectStatus().isOk()
                .expectBody()
                .jsonPath("$.status")
                .isEqualTo("APPROVAL_RECEIVED");
    }
}
