
package com.computationalbiology.p3.service;

import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.stereotype.Service;
import org.springframework.web.reactive.function.client.WebClient;

import reactor.core.publisher.Mono;

import java.util.Map;

@Service
public class ApprovalService {

    private final WebClient p2WebClient;

    @Value("${p3.backends.p2-approval-path}")
    private String approvalPath;

    public ApprovalService(
            @Qualifier("p2WebClient") WebClient p2WebClient) {
        this.p2WebClient = p2WebClient;
    }

    @PreAuthorize("hasRole('ops-approver')")
    public Mono<Map> submitDecision(
            String threadId,
            Map<String, Object> payload) {

        return p2WebClient.post()
                .uri(approvalPath, threadId)
                .bodyValue(payload)
                .retrieve()
                .bodyToMono(Map.class);
    }
}
