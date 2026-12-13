package com.biology.gateway.service.modelrouting;

import com.biology.gateway.config.ModelProperties;
import com.biology.gateway.model.ModelTask;

import io.github.resilience4j.circuitbreaker.CallNotPermittedException;
import io.github.resilience4j.circuitbreaker.CircuitBreaker;
import io.github.resilience4j.circuitbreaker.CircuitBreakerRegistry;

import io.github.resilience4j.retry.Retry;
import io.github.resilience4j.retry.RetryRegistry;

import io.github.resilience4j.reactor.circuitbreaker.operator.CircuitBreakerOperator;
import io.github.resilience4j.reactor.retry.RetryOperator;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import org.springframework.web.reactive.function.client.WebClientRequestException;
import org.springframework.web.reactive.function.client.WebClientResponseException;

import reactor.core.publisher.Mono;

import java.time.Duration;
import java.util.concurrent.TimeoutException;

@Service
public class ModelRoutingService {

    private final ModelClient modelClient;
    private final ModelProperties properties;
    private final CircuitBreakerRegistry circuitBreakers;
    private final RetryRegistry retries;
    private final Duration timeout;

    public ModelRoutingService(
            ModelClient modelClient,
            ModelProperties properties,
            CircuitBreakerRegistry circuitBreakers,
            RetryRegistry retries,
            @Value("${p3.resilience.timeout:20s}")
            Duration timeout) {

        this.modelClient = modelClient;
        this.properties = properties;
        this.circuitBreakers = circuitBreakers;
        this.retries = retries;
        this.timeout = timeout;
    }

    public Mono<ModelCallResult> generate(
            ModelTask task,
            String prompt) {

        ModelProperties.ModelProfile profile = getProfile(task);

        String primary = profile.getPrimary();
        String fallback = profile.getFallback();

        return callModel(primary, prompt)
                .map(output -> new ModelCallResult(
                        output,
                        primary,
                        false
                ))
                .onErrorResume(error -> {

                    if (!isAvailabilityFailure(error)) {
                        return Mono.error(error);
                    }

                    return callModel(fallback, prompt)
                            .map(output -> new ModelCallResult(
                                    output,
                                    fallback,
                                    true
                            ));
                });
    }

    private Mono<String> callModel(
            String modelKey,
            String prompt) {

        CircuitBreaker circuitBreaker =
                circuitBreakers.circuitBreaker(modelKey);

        Retry retry = retries.retry(modelKey);

        return Mono.defer(() ->
                        modelClient.generate(modelKey, prompt)
                )
                .timeout(timeout)
                .transformDeferred(
                        CircuitBreakerOperator.of(circuitBreaker)
                )
                .transformDeferred(
                        RetryOperator.of(retry)
                );
    }

    private ModelProperties.ModelProfile getProfile(
            ModelTask task) {

        return switch (task) {

            case CLASSIFICATION, EXTRACTION, SUMMARIZATION ->
                    properties.getClassification();

            case REASONING, RESOLUTION_PLANNING ->
                    properties.getReasoning();
        };
    }

    private boolean isAvailabilityFailure(Throwable error) {

        if (error instanceof CallNotPermittedException
                || error instanceof WebClientRequestException
                || error instanceof TimeoutException) {
            return true;
        }

        if (error instanceof WebClientResponseException response) {

            int status = response.getStatusCode().value();

            return status == 429 || status >= 500;
        }

        return false;
    }
}