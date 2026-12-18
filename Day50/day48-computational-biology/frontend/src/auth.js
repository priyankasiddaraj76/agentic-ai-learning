// DEVELOPMENT PLACEHOLDER ONLY.
// Replace this module with your existing Keycloak or Microsoft Entra OIDC client.
// Never put a client secret or provider API key in browser code.
export async function getAccessToken() {
  if (import.meta.env.DEV && import.meta.env.VITE_DEV_BYPASS_TOKEN) {
    return import.meta.env.VITE_DEV_BYPASS_TOKEN;
  }
  // The P3 dev profile permits requests without a token for local smoke tests.
  // Production must return a real short-lived access token here.
  return "";
}
