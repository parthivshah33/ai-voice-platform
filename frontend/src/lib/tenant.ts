import "server-only";

import { ApiRequestError, apiRequest, type WidgetConfig } from "./api";

const TENANT_ID = /^[a-z0-9][a-z0-9_-]{0,62}$/;

export function isSafeTenantId(tenantId: string) {
  return TENANT_ID.test(tenantId);
}

/** Public widget settings for one business. Throws ApiRequestError with status 404 when unknown. */
export async function loadWidgetConfig(tenantId: string, clientIp: string | null): Promise<WidgetConfig> {
  if (!isSafeTenantId(tenantId)) {
    throw new ApiRequestError(404, "widget_not_found", "No business uses that widget id.");
  }
  return apiRequest<WidgetConfig>(`/v1/widget/${tenantId}`, { clientIp });
}
