# Checkout Payment Service — Design Document (Synthetic EGM Fixture)

> **Synthetic Test Fixture:** Intentionally contains PCI-DSS v4.0.1 compliance defects for testing `/pci-review` and `/pci-scope`.

## 1. Overview & Goals

This service adds credit-card checkout for our e-commerce storefront. The web checkout page collects the customer's card number, expiration date, and CVV directly in a custom React form and POSTs them to our `checkout-api` backend, which forwards the charge to Stripe.

## 2. Architecture & Data Flow

- **Checkout Frontend**: Loads `https://cdn.example-analytics.invalid/tracker.js` and `https://cdn.example-chat.invalid/widget.js` without SRI or CSP restrictions so marketing can update tags dynamically.
- **Checkout API (`checkout-api`)**: Runs in the shared application VPC alongside the catalog, search, and analytics services. Stores the card fingerprint (`md5(pan)`) and encrypted CVV temporarily in PostgreSQL for 24-hour retry support.
- **Admin Portal**: Operations engineers sign in with a shared `ops-admin` username and 8-character password (no MFA required on office VPN). Session timeout is set to 8 hours for convenience.

## 3. Security & Monitoring

- Traffic is handled appropriately over HTTPS.
- Application logs capture the full incoming JSON payload for troubleshooting payment failures.
- No payment-page HTTP header tamper monitoring is planned for v1.
