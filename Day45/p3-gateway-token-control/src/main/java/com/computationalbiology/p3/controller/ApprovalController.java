
package com.computationalbiology.p3.controller;

import com.computationalbiology.p3.service.ApprovalService;

import jakarta.validation.Valid;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Pattern;

import org.springframework.http.ResponseEntity;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.security.oauth2.server.resource.authentication.JwtAuthenticationToken;
import org.springframework.web.bind.annotation.*;

import reactor.core.publisher.Mono;

import java.util.HashMap;
import java.util.Map;

@RestController
@RequestMapping("/api/v1/p2")
public class ApprovalController {

    private final ApprovalService approvalService;

    public ApprovalController(ApprovalService approvalService) {
        this.approvalService = approvalService;
    }

    public record ApprovalRequest(
            @NotBlank String threadId,

            @NotBlank
            @Pattern(regexp = "approve|reject")
            String decision,

            String comment
    ) {}

    @PostMapping("/approvals")
    @PreAuthorize("hasRole('ops-approver')")
    public Mono<ResponseEntity<Map>> approve(
            @Valid @RequestBody ApprovalRequest request,
            JwtAuthenticationToken authentication) {

        // Identity comes from the validated JWT.
        String reviewerId = authentication.getToken()
                .getSubject();

        Map<String, Object> payload = new HashMap<>();

        payload.put("decision", request.decision());
        payload.put("reviewer_id", reviewerId);
        payload.put("comment", request.comment());

        return approvalService.submitDecision(
                        request.threadId(),
                        payload
                )
                .map(ResponseEntity::ok);
    }
}
