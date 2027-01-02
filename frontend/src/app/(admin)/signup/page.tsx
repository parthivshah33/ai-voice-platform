import type { Metadata } from "next";
import { connection } from "next/server";
import { Suspense } from "react";

import { AuthShell } from "@/components/admin/auth-shell";
import { SignupForm } from "@/components/admin/auth-forms";
import { apiRequest, type AuthOptions } from "@/lib/api";
import { redirectIfSignedIn } from "@/lib/signed-in";

export const metadata: Metadata = { title: "Create your voice agent" };

export default function SignupPage() {
  return (
    <AuthShell>
      <Suspense fallback={<p>Loading…</p>}>
        <Signup />
      </Suspense>
    </AuthShell>
  );
}

async function Signup() {
  await connection();
  await redirectIfSignedIn();
  const options = await apiRequest<AuthOptions>("/v1/auth/options");
  return <SignupForm accessCodeRequired={options.access_code_required} />;
}
