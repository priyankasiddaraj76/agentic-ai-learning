package com.biology.gateway.config;

import org.springframework.boot.context.properties.ConfigurationProperties;

import java.util.HashMap;
import java.util.Map;

@ConfigurationProperties(prefix = "p3.models")
public class ModelProperties {

    private ModelProfile classification = new ModelProfile();

    private ModelProfile reasoning = new ModelProfile();

    private Map<String, ModelEndpoint> endpoints = new HashMap<>();

    public ModelProfile getClassification() {
        return classification;
    }

    public void setClassification(ModelProfile classification) {
        this.classification = classification;
    }

    public ModelProfile getReasoning() {
        return reasoning;
    }

    public void setReasoning(ModelProfile reasoning) {
        this.reasoning = reasoning;
    }

    public Map<String, ModelEndpoint> getEndpoints() {
        return endpoints;
    }

    public void setEndpoints(Map<String, ModelEndpoint> endpoints) {
        this.endpoints = endpoints;
    }

    public static class ModelProfile {

        private String primary;
        private String fallback;

        public String getPrimary() {
            return primary;
        }

        public void setPrimary(String primary) {
            this.primary = primary;
        }

        public String getFallback() {
            return fallback;
        }

        public void setFallback(String fallback) {
            this.fallback = fallback;
        }
    }

    public static class ModelEndpoint {

        private String url;
        private String model;
        private String apiKey;

        public String getUrl() {
            return url;
        }

        public void setUrl(String url) {
            this.url = url;
        }

        public String getModel() {
            return model;
        }

        public void setModel(String model) {
            this.model = model;
        }

        public String getApiKey() {
            return apiKey;
        }

        public void setApiKey(String apiKey) {
            this.apiKey = apiKey;
        }
    }
}