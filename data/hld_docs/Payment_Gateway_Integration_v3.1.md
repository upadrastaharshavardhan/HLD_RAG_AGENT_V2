# High-Level Design: Payment Gateway Integration v3.1

**Document Type:** High-Level Design (HLD)  
**Version:** 3.1  
**System:** Billing & Payments  
**Component:** Payment Gateway  
**Last Updated:** 2025-10-02  

## 1. Overview

This HLD covers the integration layer between the enterprise systems (primarily Ordering and Billing) and external payment service providers (PSPs). Version 3.1 introduces multi-PSP routing, improved fraud signals, and support for alternative payment methods.

## 2. Architecture

- **Payment Orchestration Service**: Routes authorization/capture requests based on amount, currency, risk score, and PSP health.
- **Adapter Layer**: PSP-specific adapters (Stripe, Adyen, local acquirers).
- **Tokenization Service**: Stores payment instruments securely (PCI scope reduced).
- **Fraud Scoring**: Calls external risk engine before authorization.
- **Reconciliation Job**: Daily settlement and exception handling.

## 3. Key Interfaces

### Inbound
- From Ordering Service: `AuthorizePayment`, `CapturePayment`, `RefundPayment`
- From Billing: Invoice-linked capture and credit notes

### Outbound
- PSP APIs (REST + webhooks)
- Fraud service
- Accounting / GL feed

## 4. Impact Analysis Notes

Changing the primary PSP or modifying the authorization flow has **High** impact on:
- Order confirmation latency and success rate
- Refund processing timelines
- Financial reconciliation and month-end close
- Customer experience for failed payments

Adding a new payment method (e.g., Buy-Now-Pay-Later) is typically **Medium** impact and requires:
- New adapter or extension of existing adapter
- UI/checkout changes (outside this HLD)
- Updated fraud rules
- Accounting mapping

## 5. Effort Guidance

- PSP adapter implementation + certification: 20–40 person-days
- Routing rule changes: 3–8 person-days
- New alternative payment method: 12–25 person-days
- Major fraud engine swap: 30–50 person-days

## 6. Dependencies

Strong dependency on Ordering Service for correct timing of authorize vs capture (especially for multi-item or split shipments).

---
*End of HLD – Payment Gateway Integration v3.1*