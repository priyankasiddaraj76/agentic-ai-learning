package com.biology.gateway;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.boot.context.properties.ConfigurationPropertiesScan;

@SpringBootApplication
@ConfigurationPropertiesScan
public class P3GatewayApplication {
    public static void main(String[] args) {
        SpringApplication.run(P3GatewayApplication.class, args);
    }
}
