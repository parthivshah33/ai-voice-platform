# 0014. Block unsafe crawl URLs

- Status: Accepted
- Date: 2026-12-25
- Plan ref: Phase 1

## Context

The crawler fetches tenant websites. A seed or redirect could point at localhost, a private network, a link-local address, or a cloud metadata endpoint.

## Decision

Reject unsafe URLs before crawl and after fetch, including redirects. Block localhost, loopback, private, link-local, reserved, and cloud-metadata addresses. Write new crawl output under `data/`. Do not overwrite the eval crawl.

## Consequences

- The crawler fails closed on blocked seeds.
- Pages whose final URL is unsafe are skipped.
- Public tenant hosts such as `zerodha.com` remain allowed.

## Alternatives considered

- Trust Crawl4AI defaults only. Rejected because the development plan requires explicit unsafe-URL blocking, including after redirects.
