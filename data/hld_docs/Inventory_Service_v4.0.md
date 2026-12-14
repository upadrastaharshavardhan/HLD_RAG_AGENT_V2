# High-Level Design: Inventory Service v4.0

**Document Type:** High-Level Design (HLD)  
**Version:** 4.0  
**System:** Inventory / WMS  
**Component:** Inventory  
**Last Updated:** 2025-12-01  
**Status:** Approved  

## 1. Overview

This HLD describes the Inventory Service responsible for real-time stock visibility, reservation, allocation, and replenishment signals across warehouses and channels.

## 2. Architecture

- Inventory Core Service (stock balances, reservations)
- Reservation Engine (soft / hard holds with TTL)
- Allocation Optimizer (for multi-warehouse fulfillment)
- Event Stream (stock change events to Ordering, OMS, Reporting)
- Integration adapters to WMS and 3PL systems

## 3. Key Interfaces

### Inbound
- From Ordering Service: `ReserveStock`, `ReleaseStock`, `ConfirmAllocation`
- From WMS: stock adjustment and receipt events
- From Catalog: product master updates

### Outbound
- Stock level events to Ordering and Analytics
- Replenishment recommendations to Supply Planning

## 4. Impact Notes

Changes to reservation semantics or TTL have **High** impact on:
- Order confirmation success rate
- Over-selling risk
- Downstream fulfillment prioritization

Adding a new warehouse or 3PL is typically **Medium** impact (configuration + adapter work).

## 5. Effort Guidance

- Reservation rule changes: 6–14 person-days
- New 3PL adapter: 15–30 person-days
- Major allocation algorithm change: 25–45 person-days

## 6. Dependencies

Strong coupling with Ordering Service (SOA Ordering) for reservation lifecycle. Payment capture timing also depends on successful hard reservation confirmation.

---
*End of HLD – Inventory Service v4.0*