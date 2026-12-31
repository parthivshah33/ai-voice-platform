import Script from "next/script";

export default function DemoPage() {
  return (
    <main className="min-h-screen bg-[#f3f0ea] px-6 py-16 text-[#1b2430]" style={{ colorScheme: "light" }}>
      <a className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-4 focus:bg-white focus:px-3 focus:py-2" href="#main">
        Skip to content
      </a>
      <h1 id="main" className="max-w-xl text-3xl leading-tight">Sample client homepage</h1>
      <p className="mt-4 max-w-xl text-base leading-7">
        This plain page hosts the visitor widget. Open the chat icon, start a conversation, and talk
        with the company representative.
      </p>
      <Script src="/embed.js" strategy="afterInteractive" data-tenant="zerodha" />
    </main>
  );
}
