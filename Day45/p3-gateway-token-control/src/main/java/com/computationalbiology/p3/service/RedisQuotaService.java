package com.computationalbiology.p3.service;

import com.computationalbiology.p3.model.QuotaReservation;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.data.redis.core.ReactiveStringRedisTemplate;
import org.springframework.data.redis.core.script.DefaultRedisScript;
import org.springframework.stereotype.Service;

import reactor.core.publisher.Mono;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.time.Instant;
import java.time.LocalDate;
import java.time.ZoneOffset;
import java.util.Base64;
import java.util.List;

@Service
public class RedisQuotaService {

    private final ReactiveStringRedisTemplate redis;

    @Value("${p3.quota.requests-per-minute.user:20}")
    private long userRequestLimit;

    @Value("${p3.quota.requests-per-minute.team:200}")
    private long teamRequestLimit;

    @Value("${p3.quota.tokens-per-day.user:100000}")
    private long userTokenLimit;

    @Value("${p3.quota.tokens-per-day.team:1000000}")
    private long teamTokenLimit;

    public RedisQuotaService(ReactiveStringRedisTemplate redis) {
        this.redis = redis;
    }

    private static final DefaultRedisScript<Long> RESERVE_SCRIPT =
            new DefaultRedisScript<>("""
                local userRequests = tonumber(redis.call('GET', KEYS[1]) or '0')
                local teamRequests = tonumber(redis.call('GET', KEYS[2]) or '0')

                local userTokens = tonumber(redis.call('GET', KEYS[3]) or '0')
                local teamTokens = tonumber(redis.call('GET', KEYS[4]) or '0')

                local requestAmount = tonumber(ARGV[1])
                local estimatedTokens = tonumber(ARGV[2])

                local userRequestLimit = tonumber(ARGV[3])
                local teamRequestLimit = tonumber(ARGV[4])

                local userTokenLimit = tonumber(ARGV[5])
                local teamTokenLimit = tonumber(ARGV[6])

                if userRequests + requestAmount > userRequestLimit then
                    return -1
                end

                if teamRequests + requestAmount > teamRequestLimit then
                    return -2
                end

                if userTokens + estimatedTokens > userTokenLimit then
                    return -3
                end

                if teamTokens + estimatedTokens > teamTokenLimit then
                    return -4
                end

                redis.call('INCRBY', KEYS[1], requestAmount)
                redis.call('EXPIRE', KEYS[1], 120)

                redis.call('INCRBY', KEYS[2], requestAmount)
                redis.call('EXPIRE', KEYS[2], 120)

                redis.call('INCRBY', KEYS[3], estimatedTokens)
                redis.call('EXPIRE', KEYS[3], 172800)

                redis.call('INCRBY', KEYS[4], estimatedTokens)
                redis.call('EXPIRE', KEYS[4], 172800)

                return 1
                """, Long.class);

    private static final DefaultRedisScript<Long> RECONCILE_SCRIPT =
            new DefaultRedisScript<>("""
                local reserved = tonumber(ARGV[1])
                local reconciled = tonumber(ARGV[2])
                local difference = reconciled - reserved

                redis.call('INCRBY', KEYS[1], difference)
                redis.call('INCRBY', KEYS[2], difference)

                return 1
                """, Long.class);

    public Mono<QuotaReservation> reserve(
            String userId,
            String teamId,
            long estimatedTokens) {

        String minute = String.valueOf(
                System.currentTimeMillis() / 60000
        );

        String day = LocalDate.now(ZoneOffset.UTC).toString();

        String safeUser = hash(userId);
        String safeTeam = hash(teamId);

        String userRequestKey =
                "p3:quota:requests:user:" + safeUser + ":" + minute;

        String teamRequestKey =
                "p3:quota:requests:team:" + safeTeam + ":" + minute;

        String userTokenKey =
                "p3:quota:tokens:user:" + safeUser + ":" + day;

        String teamTokenKey =
                "p3:quota:tokens:team:" + safeTeam + ":" + day;

        List<String> keys = List.of(
                userRequestKey,
                teamRequestKey,
                userTokenKey,
                teamTokenKey
        );

        return redis.execute(
                RESERVE_SCRIPT,
                keys,
                "1",
                String.valueOf(estimatedTokens),
                String.valueOf(userRequestLimit),
                String.valueOf(teamRequestLimit),
                String.valueOf(userTokenLimit),
                String.valueOf(teamTokenLimit)
        ).single().flatMap(result -> {

            if (result == -1) {
                return Mono.error(
                        new QuotaExceededException(
                                "User request rate limit exceeded",
                                secondsUntilNextMinute()
                        )
                );
            }

            if (result == -2) {
                return Mono.error(
                        new QuotaExceededException(
                                "Team request rate limit exceeded",
                                secondsUntilNextMinute()
                        )
                );
            }

            if (result == -3) {
                return Mono.error(
                        new QuotaExceededException(
                                "User daily token budget exceeded",
                                secondsUntilNextUtcDay()
                        )
                );
            }

            if (result == -4) {
                return Mono.error(
                        new QuotaExceededException(
                                "Team daily token budget exceeded",
                                secondsUntilNextUtcDay()
                        )
                );
            }

            return Mono.just(
                    new QuotaReservation(
                            userId,
                            teamId,
                            estimatedTokens,
                            userTokenKey,
                            teamTokenKey
                    )
            );
        });
    }

    public Mono<Void> reconcile(
            QuotaReservation reservation,
            long reconciledTokens) {

        return redis.execute(
                RECONCILE_SCRIPT,
                List.of(
                        reservation.userTokenKey(),
                        reservation.teamTokenKey()
                ),
                String.valueOf(reservation.reservedTokens()),
                String.valueOf(reconciledTokens)
        ).then();
    }

    private String hash(String value) {

        try {
            MessageDigest digest =
                    MessageDigest.getInstance("SHA-256");

            byte[] hash = digest.digest(
                    value.getBytes(StandardCharsets.UTF_8)
            );

            return Base64.getUrlEncoder()
                    .withoutPadding()
                    .encodeToString(hash);

        } catch (Exception exception) {
            throw new IllegalStateException(
                    "Unable to hash quota identifier",
                    exception
            );
        }
    }

    private static long secondsUntilNextMinute() {
        return 60 - Instant.now().getEpochSecond() % 60;
    }

    private static long secondsUntilNextUtcDay() {
        long nextUtcDay = LocalDate.now(ZoneOffset.UTC)
                .plusDays(1)
                .atStartOfDay(ZoneOffset.UTC)
                .toEpochSecond();

        return nextUtcDay - Instant.now().getEpochSecond();
    }
}