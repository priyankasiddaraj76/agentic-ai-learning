package com.biology.gateway.model;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;

public record ModelRequest(

        @NotNull
        ModelTask task,

        @NotBlank
        String prompt

) {}