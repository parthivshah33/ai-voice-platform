"use client";

import { useSyncExternalStore } from "react";

import { VoiceWidget } from "@/components/voice-widget";

function subscribe() {
  return () => {};
}

function readSearch() {
  return window.location.search;
}

function serverSearch() {
  return "";
}

export default function WidgetPage() {
  const search = useSyncExternalStore(subscribe, readSearch, serverSearch);
  const params = new URLSearchParams(search);
  const tenant = params.get("tenant")?.trim() || "zerodha";
  const embedded = params.get("embedded") === "1";

  return <VoiceWidget tenantId={tenant} embedded={embedded} />;
}
