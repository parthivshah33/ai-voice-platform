# 0004. Shared collection with tenant filter

- Status: Accepted
- Date: 2026-12-25
- Plan ref: A4

## Context

The product is multi-tenant. One collection per tenant is simple, but it multiplies collections as tenants grow. A shared collection needs a hard tenant boundary at search time.

## Decision

Use one shared Qdrant collection per embedding provider. Store `tenant_id` in the payload. Create a payload index on `tenant_id` with `is_tenant=true`. Filter every search by tenant.

## Consequences

- Tenant isolation depends on the filter, not on collection names.
- Tests must prove tenant A cannot read tenant B.
- Switching embedding providers still requires a separate collection.

## Alternatives considered

- One collection per tenant. Rejected because the owner replaced that earlier choice with a shared collection.
