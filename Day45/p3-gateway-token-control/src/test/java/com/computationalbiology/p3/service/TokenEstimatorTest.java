package com.computationalbiology.p3.service;

import org.junit.jupiter.api.Test;
import org.springframework.test.util.ReflectionTestUtils;

import static org.junit.jupiter.api.Assertions.assertEquals;

class TokenEstimatorTest {

    private final TokenEstimator estimator = new TokenEstimator();

    TokenEstimatorTest() {
        ReflectionTestUtils.setField(
                estimator,
                "tokensPerCharacter",
                0.25
        );
        ReflectionTestUtils.setField(
                estimator,
                "maxOutputTokens",
                2000L
        );
    }

    @Test
    void reservesEstimatedInputAndMaximumOutputTokens() {
        assertEquals(2001, estimator.estimate("abc"));
    }

    @Test
    void estimatesObservedInputAndOutputWithoutAddingOutputAllowance() {
        assertEquals(1, estimator.estimateInputTokens("abc"));
        assertEquals(2, estimator.estimateOutputTokens(5));
    }

    @Test
    void estimatesZeroInputForNullOrBlankText() {
        assertEquals(0, estimator.estimateInputTokens(null));
        assertEquals(0, estimator.estimateInputTokens("  "));
    }
}
