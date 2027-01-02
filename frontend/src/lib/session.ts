import "server-only";

import { cookies, headers } from "next/headers";

// The API session token lives only in this HttpOnly cookie, out of reach of page scripts.
const COOKIE = "vr_session";

export async function sessionToken(): Promise<string | null> {
  return (await cookies()).get(COOKIE)?.value ?? null;
}

export async function startSession(token: string, expiresAt: string) {
  (await cookies()).set(COOKIE, token, {
    httpOnly: true,
    sameSite: "lax",
    secure: process.env.NODE_ENV === "production",
    path: "/",
    expires: new Date(expiresAt),
  });
}

export async function endSession() {
  (await cookies()).delete(COOKIE);
}

/** Caddy sets X-Real-IP in production. Locally there is no proxy and this is null. */
export async function visitorIp(): Promise<string | null> {
  return (await headers()).get("x-real-ip");
}

/** The address businesses put in their snippet. */
export async function publicOrigin(): Promise<string> {
  const configured = process.env.PUBLIC_ORIGIN?.trim().replace(/\/$/, "");
  if (configured) return configured;
  const incoming = await headers();
  const protocol = incoming.get("x-forwarded-proto") ?? "http";
  return `${protocol}://${incoming.get("host") ?? "localhost:3000"}`;
}
