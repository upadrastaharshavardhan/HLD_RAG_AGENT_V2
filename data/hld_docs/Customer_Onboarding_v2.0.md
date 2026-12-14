# High-Level Design: Customer Onboarding v2.0

**Document Type:** High-Level Design (HLD)  
**Version:** 2.0  
**System:** CRM / Customer Master  
**Component:** Onboarding  
**Last Updated:** 2025-09-20  

## 1. Purpose

This document describes the high-level design for the Customer Onboarding process and supporting services in version 2.0. The goal is to reduce time-to-first-order and improve data quality at the point of registration.

## 2. Solution Overview

Onboarding is implemented as an orchestrated workflow:

1. Identity verification (email / mobile / optional KYC)
2. Profile creation in Customer Master
3. Preference capture
4. Consent management (GDPR / local regulations)
5. Welcome journey triggers (notifications, initial offers)
6. Optional credit check for certain customer segments

## 3. Components

- Onboarding API / BFF
- Workflow Engine (Temporal)
- Customer Master Service
- Identity & Access Management (IAM)
- Consent Service
- Notification Service
- Optional: Credit Bureau adapter

## 4. Impact of Changes

Modifications to the onboarding workflow or mandatory data fields have **Medium to High** impact on:
- Front-end registration forms and mobile apps
- Marketing automation journeys
- Downstream systems that consume customer events (CRM, Analytics, Loyalty)
- Compliance reporting

Adding a new verification method (e.g., biometric) is typically **Medium** impact.

## 5. Effort Estimates (indicative)

- New mandatory field + validation + propagation: 5–12 person-days
- New verification step in the workflow: 8–18 person-days
- Full redesign of onboarding UX + backend: 40–80 person-days
- Integration with new external identity provider: 15–30 person-days

## 6. Key Risks

- Regulatory differences across countries increase complexity of consent and KYC.
- Customer Master is a critical dependency; availability issues block onboarding.

---
*End of HLD – Customer Onboarding v2.0*