import "server-only";

import { redirect } from "next/navigation";

import { apiRequest } from "./api";
import { sessionToken } from "./session";

/** Send a business with a working session to the dashboard. A stale cookie shows the form. */
export async function redirectIfSignedIn() {
  const token = await sessionToken();
  if (!token) return;
  const valid = await apiRequest("/v1/me", { token }).then(
    () => true,
    () => false,
  );
  if (valid) redirect("/");
}
