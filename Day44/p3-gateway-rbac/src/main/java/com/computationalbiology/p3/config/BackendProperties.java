
package com.computationalbiology.p3.config;

import org.springframework.boot.context.properties.ConfigurationProperties;

@ConfigurationProperties(prefix = "p3.backends")
public record BackendProperties(
        String p1BaseUrl,
        String p1AskPath,
        String p2BaseUrl,
        String p2StreamPath
) {
}
