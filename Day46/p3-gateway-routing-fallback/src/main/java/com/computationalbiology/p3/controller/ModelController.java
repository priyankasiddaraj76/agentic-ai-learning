package com.biology.gateway.controller;

import com.biology.gateway.model.ModelRequest;
import com.biology.gateway.model.ModelResponse;
import com.biology.gateway.service.modelrouting.ModelRoutingService;

import jakarta.validation.Valid;

import org.springframework.web.bind.annotation.*;
import reactor.core.publisher.Mono;

@RestController
@RequestMapping("/api/v1/models")
public class ModelController {

    private final ModelRoutingService routingService;

    public ModelController(ModelRoutingService routingService) {
        this.routingService = routingService;
    }

    @PostMapping("/generate")
    public Mono<ModelResponse> generate(
            @Valid @RequestBody ModelRequest request) {

        return routingService.generate(
                        request.task(),
                        request.prompt()
                )
                .map(result -> new ModelResponse(
                        result.output(),
                        result.modelName(),
                        result.fallbackUsed()
                ));
    }
}