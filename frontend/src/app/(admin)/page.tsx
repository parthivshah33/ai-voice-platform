import type { Metadata } from "next";
import { redirect } from "next/navigation";
import { Suspense } from "react";

import { Dashboard } from "@/components/admin/dashboard";
import { ApiRequestError, apiRequest, type Me } from "@/lib/api";
import { publicOrigin, sessionToken } from "@/lib/session";

export const metadata: Metadata = { title: "Your voice agent" };

export default function HomePage() {
  return (
    <Suspense fallback={<p className="loading">Loading your dashboard…</p>}>
      <Home />
    </Suspense>
  );
}

async function Home() {
  const token = await sessionToken();
  if (!token) redirect("/login");
  let me: Me;
  try {
    me = await apiRequest<Me>("/v1/me", { token });
  } catch (error) {
    if (error instanceof ApiRequestError && error.status === 401) redirect("/login");
    throw error;
  }
  return <Dashboard me={me} origin={await publicOrigin()} />;
}
