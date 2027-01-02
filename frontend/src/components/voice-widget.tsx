"use client";

import { PipecatClient, RTVIEvent } from "@pipecat-ai/client-js";
import {
  PipecatClientAudio,
  PipecatClientProvider,
  usePipecatClient,
  useRTVIClientEvent,
} from "@pipecat-ai/client-react";
import { SmallWebRTCTransport } from "@pipecat-ai/small-webrtc-transport";
import {
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
  useSyncExternalStore,
} from "react";

import { Button } from "@/components/ui/button";

type PublicTenant = {
  tenant_id: string;
  display_name: string;
  site_url: string;
  ice_servers: { urls: string; username?: string | null; credential?: string | null }[];
};

type Line = {
  id: string;
  role: "user" | "assistant";
  text: string;
};

type CallState =
  | "idle"
  | "connecting"
  | "listening"
  | "thinking"
  | "speaking"
  | "interrupted"
  | "ended"
  | "error";

const MIC_BLOCKED =
  "Microphone access is blocked. Allow it in the browser, then try again.";
const CALL_BUSY = "A call is already in progress. Try again in a moment.";
const CALL_ENDED = "The call ended. Start a new conversation.";
const CONNECT_FAILED =
  "The call could not start. Check your connection, then try again.";
const CALLS_OFF = "Calls are unavailable right now. Try again later.";

function formatTimer(totalSeconds: number) {
  const minutes = Math.floor(totalSeconds / 60);
  const seconds = totalSeconds % 60;
  return `${minutes}:${seconds.toString().padStart(2, "0")}`;
}

function statusWord(state: CallState) {
  switch (state) {
    case "connecting":
      return "Connecting…";
    case "listening":
      return "Listening";
    case "thinking":
      return "Thinking";
    case "speaking":
      return "Speaking…";
    case "interrupted":
      return "Interrupted";
    case "ended":
      return "Call ended";
    case "error":
      return "Can’t start";
    default:
      return "Ready";
  }
}

function WaveMark() {
  return (
    <svg aria-hidden="true" viewBox="0 0 24 24" className="h-6 w-6">
      <path
        d="M4 12c1.2-3 2.2-3 3.4 0s2.2 3 3.4 0 2.2-3 3.4 0 2.2 3 3.4 0"
        fill="none"
        stroke="currentColor"
        strokeWidth="1.8"
        strokeLinecap="round"
      />
    </svg>
  );
}

function WidgetPanel({
  tenant,
  embedded,
  inline,
}: {
  tenant: PublicTenant;
  embedded: boolean;
  inline: boolean;
}) {
  const client = usePipecatClient();
  const panelRef = useRef<HTMLElement>(null);
  const [state, setState] = useState<CallState>("idle");
  const [error, setError] = useState<string | null>(null);
  const [lines, setLines] = useState<Line[]>([]);
  const [liveAssistant, setLiveAssistant] = useState("");
  const [elapsed, setElapsed] = useState(0);
  const [callStartedAt, setCallStartedAt] = useState<number | null>(null);
  const liveAssistantRef = useRef("");
  const inCall = state !== "idle" && state !== "ended" && state !== "error";

  useEffect(() => {
    // Inside the dashboard the widget is one part of a page, so it must not take focus.
    if (!inline) panelRef.current?.focus();
  }, [inline]);

  useEffect(() => {
    if (!callStartedAt) return;
    const timer = window.setInterval(() => {
      setElapsed(Math.floor((Date.now() - callStartedAt) / 1000));
    }, 500);
    return () => window.clearInterval(timer);
  }, [callStartedAt]);

  useEffect(() => {
    function onKey(event: KeyboardEvent) {
      if (event.key !== "Escape") return;
      if (embedded) {
        window.parent.postMessage({ type: "voicerag:minimize" }, "*");
      }
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [embedded]);

  useRTVIClientEvent(RTVIEvent.UserStartedSpeaking, () => {
    setState((current) =>
      current === "speaking" ? "interrupted" : "listening",
    );
  });
  useRTVIClientEvent(RTVIEvent.UserStoppedSpeaking, () => {
    setState((current) => (current === "speaking" ? current : "thinking"));
  });
  useRTVIClientEvent(RTVIEvent.BotStartedSpeaking, () => {
    setState("speaking");
  });
  useRTVIClientEvent(RTVIEvent.BotStoppedSpeaking, () => {
    const spoken = liveAssistantRef.current;
    if (spoken) {
      setLines((linesNow) => [
        ...linesNow,
        { id: `a-${Date.now()}`, role: "assistant", text: spoken },
      ]);
    }
    liveAssistantRef.current = "";
    setLiveAssistant("");
    setState("listening");
  });
  useRTVIClientEvent(RTVIEvent.BotInterrupted, () => {
    liveAssistantRef.current = "";
    setLiveAssistant("");
    setState("interrupted");
  });
  useRTVIClientEvent(RTVIEvent.UserInput, (data) => {
    if (data.input_type !== "transcription" || !data.final || !data.text.trim())
      return;
    setLines((current) => [
      ...current,
      { id: `u-${data.timestamp}`, role: "user", text: data.text.trim() },
    ]);
    setState("thinking");
  });
  useRTVIClientEvent(RTVIEvent.BotOutput, (data) => {
    if (!data.text?.trim()) return;
    liveAssistantRef.current = data.text.trim();
    setLiveAssistant(data.text.trim());
  });
  useRTVIClientEvent(RTVIEvent.Disconnected, () => {
    setCallStartedAt(null);
    liveAssistantRef.current = "";
    setLiveAssistant("");
    setState((current) =>
      current === "idle" || current === "error" ? current : "ended",
    );
    setError((current) => current ?? CALL_ENDED);
  });
  useRTVIClientEvent(RTVIEvent.Error, () => {
    setState("error");
    setError(CONNECT_FAILED);
  });

  const startCall = useCallback(async () => {
    if (!client) return;
    setError(null);
    setLines([]);
    liveAssistantRef.current = "";
    setLiveAssistant("");
    setElapsed(0);
    setState("connecting");
    try {
      await client.initDevices();
    } catch {
      setState("error");
      setError(MIC_BLOCKED);
      return;
    }
    try {
      setCallStartedAt(Date.now());
      await client.connect({
        webrtcRequestParams: {
          endpoint: `/api/widget/${encodeURIComponent(tenant.tenant_id)}/offer`,
        },
        iceConfig: {
          iceServers: tenant.ice_servers.map((server) => ({
            urls: server.urls,
            username: server.username ?? undefined,
            credential: server.credential ?? undefined,
          })),
        },
      });
      setState("listening");
    } catch (caught) {
      setCallStartedAt(null);
      const status = (caught as { status?: number } | null)?.status;
      setState("error");
      setError(
        status === 409
          ? CALL_BUSY
          : status === 424
            ? CALLS_OFF
            : CONNECT_FAILED,
      );
      try {
        await client.disconnect();
      } catch {
        /* The next Start creates a fresh call. */
      }
    }
  }, [client, tenant]);

  const endCall = useCallback(async () => {
    if (!client) return;
    await client.disconnect();
    setCallStartedAt(null);
    liveAssistantRef.current = "";
    setLiveAssistant("");
    setState("ended");
    setError(CALL_ENDED);
  }, [client]);

  const word = statusWord(state);
  const speaking = state === "speaking";
  const interrupted = state === "interrupted";

  return (
    <section
      ref={panelRef}
      tabIndex={-1}
      className="widget-panel"
      aria-labelledby="widget-tenant"
    >
      <header className="widget-header">
        <p id="widget-tenant" className="widget-tenant" translate="no">
          {tenant.display_name}
        </p>
        {inCall || (embedded && !inline) ? (
          <Button
            type="button"
            variant="ghost"
            className="widget-end"
            onClick={() => {
              if (inCall) {
                void endCall();
                return;
              }
              window.parent.postMessage({ type: "voicerag:minimize" }, "*");
            }}
          >
            {inCall ? "End" : "Close"}
          </Button>
        ) : null}
      </header>

      <div className="widget-status-field">
        <p
          className={`widget-status font-status ${speaking ? "is-speaking" : ""} ${interrupted ? "is-interrupted" : ""} ${state === "error" ? "is-error" : ""}`}
          aria-live="polite"
        >
          {word}
        </p>
        {inCall ? <p className="widget-timer">{formatTimer(elapsed)}</p> : null}
        {error ? (
          <p className="widget-error" role="alert">
            {error}
          </p>
        ) : null}
      </div>

      <ol className="widget-transcript" aria-label="Conversation">
        {lines.length === 0 && !liveAssistant ? (
          <li className="widget-empty">
            Your questions and replies will appear here.
          </li>
        ) : null}
        {lines.map((line) => (
          <li key={line.id}>
            <span translate={line.role === "assistant" ? "no" : undefined}>
              {line.role === "user" ? "You" : tenant.display_name}
            </span>
            {" · "}
            {line.text}
          </li>
        ))}
        {liveAssistant ? (
          <li>
            <span translate="no">{tenant.display_name}</span>
            {" · "}
            {liveAssistant}
          </li>
        ) : null}
      </ol>

      <div className="widget-talk-row">
        {state === "idle" || state === "ended" || state === "error" ? (
          <Button
            type="button"
            className="widget-talk"
            aria-label="Start conversation"
            onClick={() => void startCall()}
            disabled={!client}
          >
            Talk
          </Button>
        ) : (
          <div className="widget-live" aria-hidden="true">
            <WaveMark />
          </div>
        )}
      </div>
      <PipecatClientAudio />
    </section>
  );
}

function subscribeToNothing() {
  return () => {};
}

function clientMounted() {
  return true;
}

function serverMounted() {
  return false;
}

function ConnectingPanel() {
  return (
    <section className="widget-panel">
      <p className="widget-status font-status">Connecting…</p>
    </section>
  );
}

function frameClass(embedded: boolean, inline: boolean) {
  if (inline) return "widget-inline";
  return embedded ? "widget-embed" : "widget-stage";
}

export function VoiceWidget({
  tenantId,
  embedded = false,
  inline = false,
}: {
  tenantId: string;
  /** Loaded in the snippet's iframe. */
  embedded?: boolean;
  /** Part of the dashboard page. */
  inline?: boolean;
}) {
  const mounted = useSyncExternalStore(
    subscribeToNothing,
    clientMounted,
    serverMounted,
  );
  if (!mounted) {
    return (
      <div className={frameClass(embedded, inline)}>
        <ConnectingPanel />
      </div>
    );
  }
  return (
    <MountedVoiceWidget tenantId={tenantId} embedded={embedded} inline={inline} />
  );
}

function MountedVoiceWidget({
  tenantId,
  embedded,
  inline,
}: {
  tenantId: string;
  embedded: boolean;
  inline: boolean;
}) {
  const [tenant, setTenant] = useState<PublicTenant | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [client] = useState(
    () =>
      new PipecatClient({
        transport: new SmallWebRTCTransport(),
        enableMic: true,
        enableCam: false,
      }),
  );

  useEffect(() => {
    let cancelled = false;
    fetch(`/api/widget-config?tenant=${encodeURIComponent(tenantId)}`)
      .then(async (response) => {
        if (!response.ok) throw new Error("Unknown tenant");
        return (await response.json()) as PublicTenant;
      })
      .then((config) => {
        if (!cancelled) setTenant(config);
      })
      .catch(() => {
        if (!cancelled)
          setLoadError(
            "This widget is unavailable. Check the data-tenant value in the snippet.",
          );
      });
    return () => {
      cancelled = true;
    };
  }, [tenantId]);

  useEffect(() => {
    return () => {
      void client.disconnect();
    };
  }, [client]);

  const body = useMemo(() => {
    if (loadError) {
      return (
        <section className="widget-panel" aria-live="polite">
          <p className="widget-error">{loadError}</p>
        </section>
      );
    }
    if (!tenant) {
      return <ConnectingPanel />;
    }
    return (
      <PipecatClientProvider client={client}>
        <WidgetPanel tenant={tenant} embedded={embedded} inline={inline} />
      </PipecatClientProvider>
    );
  }, [client, embedded, inline, loadError, tenant]);

  return <div className={frameClass(embedded, inline)}>{body}</div>;
}
