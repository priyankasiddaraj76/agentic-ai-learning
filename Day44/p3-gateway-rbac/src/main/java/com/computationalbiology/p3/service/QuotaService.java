
package com.computationalbiology.p3.service;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.web.server.ResponseStatusException;

import java.time.Instant;
import java.util.concurrent.ConcurrentHashMap;

@Service
public class QuotaService {

    @Value("${p3.quota.requests-per-minute:20}")
    private int maxRequestsPerMinute;

    private final ConcurrentHashMap<String, UserBucket> buckets =
            new ConcurrentHashMap<>();

    public void consume(String userId) {

        UserBucket bucket = buckets.computeIfAbsent(
                userId,
                ignored -> new UserBucket()
        );

        synchronized (bucket) {

            long currentMinute = Instant.now().getEpochSecond() / 60;

            if (bucket.window != currentMinute) {
                bucket.window = currentMinute;
                bucket.count = 0;
            }

            if (bucket.count >= maxRequestsPerMinute) {
                throw new ResponseStatusException(
                        HttpStatus.TOO_MANY_REQUESTS,
                        "Request quota exceeded. Try again next minute."
                );
            }

            bucket.count++;
        }
    }

    private static class UserBucket {
        private long window = -1;
        private int count = 0;
    }
}
