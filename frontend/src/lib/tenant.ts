import { readFile } from "node:fs/promises";
import path from "node:path";
import { parse } from "yaml";

export type PublicTenantConfig = {
  tenant_id: string;
  display_name: string;
  site_url: string;
};

const TENANT_ID = /^[A-Za-z0-9][A-Za-z0-9_-]*$/;

function tenantsDir() {
  return path.resolve(process.cwd(), "..", "backend", "config", "tenants");
}

export function isSafeTenantId(tenantId: string) {
  return Boolean(tenantId) && TENANT_ID.test(tenantId) && !tenantId.includes("..");
}

export async function loadPublicTenant(tenantId: string): Promise<PublicTenantConfig> {
  if (!isSafeTenantId(tenantId)) {
    throw new Error("Unknown tenant");
  }

  const file = path.join(tenantsDir(), `${tenantId}.yaml`);
  const raw = await readFile(file, "utf8");
  const data = parse(raw) as Record<string, unknown>;
  const loadedId = String(data.tenant_id ?? "").trim();
  const displayName = String(data.display_name ?? "").trim();
  const siteUrl = String(data.site_url ?? "").trim();

  if (loadedId !== tenantId || !displayName || !siteUrl) {
    throw new Error("Unknown tenant");
  }

  return {
    tenant_id: loadedId,
    display_name: displayName,
    site_url: siteUrl,
  };
}
