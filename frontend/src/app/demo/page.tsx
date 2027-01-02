import type { Metadata } from "next";
import Script from "next/script";
import { Suspense } from "react";

import { ApiRequestError } from "@/lib/api";
import { visitorIp } from "@/lib/session";
import { loadWidgetConfig } from "@/lib/tenant";

export const metadata: Metadata = { title: "Sample page" };

export default function DemoPage({ searchParams }: PageProps<"/demo">) {
  return (
    <main className="min-h-screen bg-white px-6 py-16 text-[#1b2430]" style={{ colorScheme: "light" }}>
      <div className="mx-auto max-w-xl">
        <Suspense fallback={<p>Loading the sample page…</p>}>
          <SamplePage searchParams={searchParams} />
        </Suspense>
      </div>
    </main>
  );
}

async function SamplePage({ searchParams }: Pick<PageProps<"/demo">, "searchParams">) {
  const { tenant } = await searchParams;
  const tenantId = typeof tenant === "string" ? tenant : "";
  let config;
  try {
    config = await loadWidgetConfig(tenantId, await visitorIp());
  } catch (error) {
    const unknown = error instanceof ApiRequestError && error.status === 404;
    return (
      <p>
        {unknown
          ? "No business uses that widget id. Open this page from your dashboard."
          : "The sample page is unavailable right now. Reload in a moment."}
      </p>
    );
  }
  return (
    <>
      <h1 className="text-3xl leading-tight font-semibold">{config.display_name}</h1>
      <p className="mt-4 text-base leading-7">
        This is a sample page standing in for your website. The button in the bottom corner comes from your
        snippet. Open it, choose Talk and ask about something on your site.
      </p>
      <p className="mt-4 text-base leading-7">
        Visitors stay on your page while they talk, and the call ends when they choose End.
      </p>
      <Script src="/embed.js" strategy="afterInteractive" data-tenant={config.tenant_id} />
    </>
  );
}
