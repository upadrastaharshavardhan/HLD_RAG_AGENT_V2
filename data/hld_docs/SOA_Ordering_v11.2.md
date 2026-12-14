# High-Level Design: SOA Ordering Service v11.2

**Document Type:** High-Level Design (HLD)  
**Version:** 11.2  
**System:** Order Management / SOA  
**Component:** Ordering  
**Last Updated:** 2025-11-15  
**Status:** Approved  

## 1. Introduction

This HLD describes the architecture and design of the SOA Ordering Service version 11.2. The service is responsible for order capture, validation, enrichment, and orchestration of downstream fulfillment and billing processes within the enterprise Service-Oriented Architecture.

### 1.1 Scope
- In-scope: Order creation, modification, cancellation, status tracking, and event publishing.
- Out-of-scope: Physical inventory reservation (handled by Inventory Service), payment authorization (handled by Payment Gateway), and last-mile delivery.

### 1.2 Objectives
- Support multi-channel order capture (web, mobile, partner API, call-center).
- Provide near-real-time order status visibility.
- Enable extensible promotion and pricing rules.
- Maintain strong consistency for order state while allowing eventual consistency for secondary data.

## 2. Architecture Overview

The Ordering Service follows a layered microservices pattern inside the SOA domain:

- **API Gateway / Edge**: Authenticates requests and routes to Ordering API.
- **Ordering API (REST + Async)**: Synchronous REST for create/update/query; Kafka for domain events.
- **Order Domain Service**: Core business logic, state machine, validation rules.
- **Order Repository**: PostgreSQL for transactional state + Elasticsearch for search/read models.
- **Integration Adapters**: Outbound adapters to Inventory, Payment, Billing, Notification, and CRM services.

### 2.1 Key Components
| Component              | Responsibility                              | Technology          |
|------------------------|---------------------------------------------|---------------------|
| Ordering API           | Public contract, validation, orchestration  | Spring Boot / Java  |
| Order State Machine    | Lifecycle management                        | Custom + Temporal   |
| Pricing Engine         | Promotions, discounts, tax calculation      | Rules engine        |
| Event Publisher        | Domain events (OrderCreated, etc.)          | Kafka               |
| Saga Coordinator       | Distributed transaction for order placement | Temporal / Camunda  |

## 3. Interfaces & Dependencies

### 3.1 Inbound Interfaces
- REST API: `POST /orders`, `PUT /orders/{id}`, `GET /orders/{id}`, `POST /orders/{id}/cancel`
- Partner B2B API (versioned)
- Event: `OrderImportRequested` (from batch / legacy systems)

### 3.2 Outbound Dependencies
- **Inventory Service**: Reserve / release stock (sync + compensating)
- **Payment Gateway**: Authorize / capture / refund
- **Billing Service**: Create invoice / credit note
- **Notification Service**: Order confirmation, status updates
- **Customer Master (CRM)**: Validate customer, fetch preferences
- **Catalog Service**: Product details, price lists

### 3.3 Impact of Changes
Any change to the Order state machine or pricing rules has **High** impact on:
- Inventory reservation logic
- Payment capture timing
- Billing invoice generation
- Downstream reporting and analytics

Changes to partner API contracts require coordinated release with external partners (typically 4–6 weeks lead time).

## 4. Data Model (High Level)

Core entities: Order, OrderLine, PaymentInfo, ShippingAddress, OrderStatusHistory, PromotionApplied.

Order status lifecycle: DRAFT → VALIDATED → RESERVED → AUTHORIZED → CONFIRMED → FULFILLING → COMPLETED / CANCELLED / FAILED.

## 5. Non-Functional Requirements

- Availability: 99.95%
- Latency: p95 < 400 ms for order create
- Throughput: 500 orders/sec peak
- Auditability: Full event sourcing for order state changes
- Security: OAuth2 + mTLS for internal service calls

## 6. Effort & Complexity Notes (from prior estimates)

- Major state machine changes: typically 15–25 person-days
- New outbound integration: 8–15 person-days including contract testing
- Partner API version bump: 10–20 person-days + partner coordination
- Pricing rule engine extension: 5–12 person-days depending on rule complexity

## 7. Risks & Open Items

- Dependency on Temporal for long-running sagas; operational maturity still being improved.
- Legacy inventory system has limited compensating transaction support.
- Tax calculation rules vary by jurisdiction and require frequent updates.

---
*End of HLD – SOA Ordering v11.2*