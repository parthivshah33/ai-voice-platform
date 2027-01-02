import { ApiRequestError } from "@/lib/api";
import { visitorIp } from "@/lib/session";
import { loadWidgetConfig } from "@/lib/tenant";

// embed.js reads this from the client's own website, so any origin may call it.
const HEADERS = { "Cache-Control": "no-store", "Access-Control-Allow-Origin": "*" };

export async function GET(request: Request) {
  const clientIp = await visitorIp();
  const tenant = new URL(request.url).searchParams.get("tenant")?.trim() ?? "";
  try {
    const config = await loadWidgetConfig(tenant, clientIp);
    return Response.json(config, { headers: HEADERS });
  } catch (error) {
    const status = error instanceof ApiRequestError && [404, 429].includes(error.status) ? error.status : 502;
    const message = status === 404 ? "Unknown business" : "The widget is unavailable";
    return Response.json({ error: message }, { status, headers: HEADERS });
  }
}
