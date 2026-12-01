/**
 * EcoSort AI — Frontend Runtime Configuration
 *
 * For local development (same-origin Flask server), leave API_BASE_URL as "".
 * When deployed separately on Vercel, set API_BASE_URL to your deployed
 * backend URL without a trailing slash, e.g.:
 *   API_BASE_URL: "https://your-ecosort-backend.vercel.app"
 */
window.ECOSORT_CONFIG = {
  API_BASE_URL: "https://ecosort-ai-wvpn.onrender.com",
};
