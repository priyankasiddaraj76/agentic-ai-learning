package com.biology.gateway.config;

import io.github.resilience4j.circuitbreaker.CircuitBreakerConfig;
import io.github.resilience4j.circuitbreaker.CircuitBreakerRegistry;
import io.github.resilience4j.retry.RetryConfig;
import io.github.resilience4j.retry.RetryRegistry;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.context.properties.EnableConfigurationProperties;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

import java.time.Duration;

@Configuration
@EnableConfigurationProperties(ModelProperties.class)
public class ModelResilienceConfig {

    @Bean
    public CircuitBreakerRegistry circuitBreakerRegistry(
            @Value("${p3.resilience.circuit-breaker.sliding-window-size:10}")
            int windowSize,

            @Value("${p3.resilience.circuit-breaker.minimum-number-of-calls:5}")
            int minimumCalls,

            @Value("${p3.resilience.circuit-breaker.failure-rate-threshold:50}")
            float failureThreshold,

            @Value("${p3.resilience.circuit-breaker.wait-duration-in-open-state:30s}")
            Duration waitDuration) {

        CircuitBreakerConfig config =
                CircuitBreakerConfig.custom()
                        .slidingWindowSize(windowSize)
                        .minimumNumberOfCalls(minimumCalls)
                        .failureRateThreshold(failureThreshold)
                        .waitDurationInOpenState(waitDuration)
                        .build();

        return CircuitBreakerRegistry.of(config);
    }

    @Bean
    public RetryRegistry retryRegistry(
            @Value("${p3.resilience.retry-attempts:3}")
            int attempts,

            @Value("${p3.resilience.retry-wait:500ms}")
            Duration waitDuration) {

        RetryConfig config =
                RetryConfig.custom()
                        .maxAttempts(attempts)
                        .waitDuration(waitDuration)
                        .retryExceptions(
                                java.io.IOException.class,
                                java.util.concurrent.TimeoutException.class
                        )
                        .build();

        return RetryRegistry.of(config);
    }
}