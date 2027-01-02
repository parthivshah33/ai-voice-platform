import { ApiRequestError, apiRequest, type Me } from "@/lib/api";
import { sessionToken } from "@/lib/session";

/** Training progress for the signed-in business. The dashboard polls this. */
export async function GET() {
  const token = await sessionToken();
  if (!token) return Response.json({ error: "Signed out" }, { status: 401 });
  try {
    const me = await apiRequest<Me>("/v1/me", { token });
    return Response.json(
      { latest_job: me.latest_job, has_content: me.has_content },
      { headers: { "Cache-Control": "no-store" } },
    );
  } catch (error) {
    const signedOut = error instanceof ApiRequestError && error.status === 401;
    return Response.json({ error: signedOut ? "Signed out" : "Unavailable" }, { status: signedOut ? 401 : 502 });
  }
}
