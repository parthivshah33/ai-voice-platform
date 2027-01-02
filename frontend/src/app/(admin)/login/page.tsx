import type { Metadata } from "next";
import { Suspense } from "react";

import { AuthShell } from "@/components/admin/auth-shell";
import { LoginForm } from "@/components/admin/auth-forms";
import { redirectIfSignedIn } from "@/lib/signed-in";

export const metadata: Metadata = { title: "Sign in" };

export default function LoginPage() {
  return (
    <AuthShell>
      <Suspense fallback={<p>Loading…</p>}>
        <Login />
      </Suspense>
    </AuthShell>
  );
}

async function Login() {
  await redirectIfSignedIn();
  return <LoginForm />;
}
