
package com.computationalbiology.p3.service;

import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;
import reactor.core.publisher.Mono;
import reactor.core.scheduler.Schedulers;

import java.util.UUID;

@Service
public class AuditService {

    private final JdbcTemplate jdbcTemplate;

    public AuditService(JdbcTemplate jdbcTemplate) {
        this.jdbcTemplate = jdbcTemplate;
    }

    public Mono<Void> record(
            UUID requestId,
            String userId,
            String route,
            String outcome) {

        return Mono.fromRunnable(() ->
                jdbcTemplate.update("""
                    INSERT INTO public.p3_audit_events
                        (request_id, user_id, route, outcome)
                    VALUES (?, ?, ?, ?)
                    """,
                    requestId,
                    userId,
                    route,
                    outcome
                )
        ).subscribeOn(Schedulers.boundedElastic()).then();
    }
}
