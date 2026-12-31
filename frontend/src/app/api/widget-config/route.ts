import { connection } from "next/server";

import { loadPublicTenant } from "@/lib/tenant";

export async function GET(request: Request) {
  await connection();
  const tenant = new URL(request.url).searchParams.get("tenant")?.trim() || "zerodha";

  try {
    const config = await loadPublicTenant(tenant);
    return Response.json(config, {
      headers: { "Cache-Control": "no-store" },
    });
  } catch {
    return Response.json({ error: "Unknown tenant" }, { status: 404 });
  }
}
