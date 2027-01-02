import { ApiRequestError, apiFetch } from "@/lib/api";
import { visitorIp } from "@/lib/session";
import { isSafeTenantId } from "@/lib/tenant";

// WebRTC signalling only: SDP and ICE candidates. Audio goes straight to the API over UDP.
const MAX_BODY = 100_000;

function failure(status: number, code: string) {
  return Response.json({ error: { code } }, { status });
}

async function forward(request: Request, tenant: string, method: "POST" | "PATCH") {
  if (!isSafeTenantId(tenant)) return failure(404, "widget_not_found");
  const body = await request.text();
  if (body.length > MAX_BODY) return failure(413, "too_large");
  try {
    const response = await apiFetch(`/v1/widget/${tenant}/voice/offer`, {
      method,
      body,
      clientIp: await visitorIp(),
    });
    const answer = await response.text();
    // The WebRTC client retries 5xx answers. These will not succeed on a retry, so send 4xx.
    if (response.status >= 500) {
      const busy = answer.includes("voice_busy");
      return failure(busy ? 409 : 424, busy ? "voice_busy" : "voice_unavailable");
    }
    return new Response(answer, { status: response.status, headers: { "Content-Type": "application/json" } });
  } catch (error) {
    if (error instanceof ApiRequestError) return failure(424, "voice_unavailable");
    throw error;
  }
}

export async function POST(request: Request, { params }: RouteContext<"/api/widget/[tenant]/offer">) {
  return forward(request, (await params).tenant, "POST");
}

export async function PATCH(request: Request, { params }: RouteContext<"/api/widget/[tenant]/offer">) {
  return forward(request, (await params).tenant, "PATCH");
}
