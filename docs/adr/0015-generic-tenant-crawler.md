# 0015. Generic tenant crawler

- Status: Accepted
- Date: 2026-12-26
- Plan ref: Phase 1

## Context

The first tenant is Zerodha, and the notebook crawler skipped `/varsity` on the main homepage seed so that subtree would not consume the homepage page budget. That branch lived in crawler code as a tenant-specific condition. Client onboarding needs one crawler that works for any company website. Tenant differences belong in tenant YAML: seeds, site URL, and allow-listed hosts.

## Decision

Keep crawler code tenant-agnostic. Remove host- or path-specific branches such as the Zerodha Varsity skip. Apply generic crawl rules that any website needs:

- Keep HTML pages and skip non-HTML downloads by file extension.
- Skip common non-content paths such as login, cart, CMS admin, and feeds.
- Skip comment-reply and session query parameters.
- When a tenant lists several seeds, a broader seed leaves a more specific seed's URL subtree to that seed.
- Keep existing generic HTML extraction: drop `nav`, `footer`, `header`, and similar chrome tags.
- Keep unsafe-URL blocking and tenant `allow_hosts` checks.

Put the skip lists in `backend/config/ingestion.yaml` so later crawler tuning does not require code changes.

## Consequences

- Adding a tenant means adding `backend/config/tenants/<tenant>.yaml`, without crawler code changes.
- A homepage seed no longer hard-codes one client's documentation path. Overlapping seeds are handled by the generic subtree rule.
- `../../notebooks/rag pipelines notebooks/crawler.ipynb` loads tenant YAML and calls the same package crawler.
- Cleaner rules that still mention one tenant's support host or comment threads are outside this crawler change.

## Alternatives considered

- Keep the Varsity skip and add more tenant `if` branches as clients are onboarded. Rejected because crawler logic would become a pile of client special cases.
- Move the Varsity skip into Zerodha tenant YAML. Rejected for now because the owner asked for generic crawler logic first, with tenant path exceptions left for later tuning.
- Use Crawl4AI `ContentTypeFilter` limited to `text/html`. Rejected because it also drops common HTML URLs that end in `.php` or `.aspx`.
