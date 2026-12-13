package com.computationalbiology.p3;

import org.junit.jupiter.api.Test;
import org.springframework.boot.test.context.SpringBootTest;

@SpringBootTest(
        properties = {
                "JWT_ISSUER_URI=https://issuer.example.com",
                "JWT_AUDIENCE=p3-gateway",
                "spring.sql.init.mode=never"
        }
)
class P3GatewayApplicationTests {

	@Test
	void contextLoads() {
	}

}
