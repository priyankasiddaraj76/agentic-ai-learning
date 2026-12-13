package com.computationalbiology.p3.config;

import org.junit.jupiter.api.Test;
import org.springframework.security.core.GrantedAuthority;
import org.springframework.security.oauth2.jwt.Jwt;

import java.time.Instant;
import java.util.List;
import java.util.Set;
import java.util.stream.Collectors;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

class JwtRoleConverterTest {

    private final JwtRoleConverter converter = new JwtRoleConverter();

    @Test
    void convertsRolesClaimAndPreservesScopeAuthorities() {
        Jwt jwt = token(List.of("ops-approver", "ROLE_researcher"))
                .claim("scope", "read write")
                .build();

        Set<String> authorities = converter.convert(jwt).stream()
                .map(GrantedAuthority::getAuthority)
                .collect(Collectors.toSet());

        assertEquals(
                Set.of(
                        "ROLE_ops-approver",
                        "ROLE_researcher",
                        "SCOPE_read",
                        "SCOPE_write"
                ),
                authorities
        );
    }

    @Test
    void acceptsSingleRoleStringAndTrimsWhitespace() {
        Jwt jwt = token("ops-approver ").build();

        Set<String> authorities = converter.convert(jwt).stream()
                .map(GrantedAuthority::getAuthority)
                .collect(Collectors.toSet());

        assertEquals(Set.of("ROLE_ops-approver"), authorities);
    }

    @Test
    void ignoresUnsupportedRoleClaimShapes() {
        Jwt jwt = token(List.of(12, true, " ")).build();

        assertTrue(converter.convert(jwt).isEmpty());
    }

    private static Jwt.Builder token(Object roles) {
        return Jwt.withTokenValue("test-token")
                .header("alg", "none")
                .subject("reviewer-1")
                .issuedAt(Instant.now())
                .expiresAt(Instant.now().plusSeconds(300))
                .claim("roles", roles);
    }
}
