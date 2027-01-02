"use client";

import { useRouter } from "next/navigation";
import { startTransition, useActionState, useEffect, useRef, useState } from "react";

import { logoutAction, trainAction, type FormState } from "@/app/actions";
import { VoiceWidget } from "@/components/voice-widget";
import type { Job, Me } from "@/lib/api";

import { VoiceLine } from "./voice-line";

type Status = Pick<Me, "latest_job" | "has_content">;
type Phase = "untrained" | "queued" | "crawling" | "indexing" | "ready" | "failed";

const PAGE_CHOICES = [
  { value: 5, label: "5 (quick test)" },
  { value: 25, label: "25" },
  { value: 100, label: "100" },
];

const PROGRESS = {
  queued: "Waiting to start",
  crawling: "Reading your pages",
  indexing: "Building your agent’s knowledge",
} as const;

function isActive(job: Job | null | undefined) {
  return job?.status === "queued" || job?.status === "running";
}

function phaseOf({ latest_job: job, has_content }: Status): Phase {
  if (job?.status === "queued") return "queued";
  if (job?.status === "running") return job.stage ?? "crawling";
  if (job?.status === "failed") return "failed";
  return has_content ? "ready" : "untrained";
}

function failureAdvice(error: string | null | undefined) {
  if (!error || error.includes("worker log")) return "Something went wrong on our side. Train again in a moment.";
  if (error.includes("worker stopped")) return "Training was interrupted. Train again.";
  return `${error} Check the page addresses, then train again.`;
}

function clock(totalSeconds: number) {
  return `${Math.floor(totalSeconds / 60)}:${String(totalSeconds % 60).padStart(2, "0")}`;
}

/** Poll while a job is queued or running. Returns the latest status and whether the server answered. */
function useTrainingStatus(initial: Status) {
  const router = useRouter();
  const [seen, setSeen] = useState(initial);
  const [status, setStatus] = useState(initial);
  const [unreachable, setUnreachable] = useState(false);
  // A form action re-renders the page with newer data than the last poll.
  if (seen !== initial) {
    setSeen(initial);
    setStatus(initial);
  }

  const active = isActive(status.latest_job);
  useEffect(() => {
    if (!active) return;
    let stopped = false;
    let timer: number;
    async function poll() {
      try {
        const response = await fetch("/api/status", { cache: "no-store" });
        if (response.status === 401) {
          router.replace("/login");
          return;
        }
        if (!response.ok) throw new Error("unavailable");
        const next = (await response.json()) as Status;
        if (stopped) return;
        setStatus(next);
        setUnreachable(false);
      } catch {
        if (!stopped) setUnreachable(true);
      }
      if (!stopped) timer = window.setTimeout(poll, 3000);
    }
    timer = window.setTimeout(poll, 3000);
    return () => {
      stopped = true;
      window.clearTimeout(timer);
    };
  }, [active, router]);

  return { status, unreachable: active && unreachable };
}

/** Seconds since a job was queued, or null before the browser has a clock reading. */
function useElapsed(job: Job | null | undefined) {
  const [now, setNow] = useState<number | null>(null);
  const active = isActive(job);
  useEffect(() => {
    if (!active) return;
    const timer = window.setInterval(() => setNow(Date.now()), 1000);
    return () => window.clearInterval(timer);
  }, [active]);
  if (!job || !active || now === null) return null;
  return Math.max(0, Math.floor((now - Date.parse(job.created_at)) / 1000));
}

function Progress({ phase, status }: { phase: Phase; status: Status }) {
  const job = status.latest_job;
  const elapsed = useElapsed(job);
  if (phase === "queued" || phase === "crawling" || phase === "indexing") {
    return (
      <>
        <p className="progress" role="status">
          {PROGRESS[phase]}
          {elapsed === null ? null : (
            <span className="elapsed" aria-hidden="true">
              {" "}
              {clock(elapsed)}
            </span>
          )}
        </p>
        {phase === "queued" && elapsed !== null && elapsed > 30 ? (
          <p className="hint">This is taking longer than usual. It starts as soon as the queue is free.</p>
        ) : null}
      </>
    );
  }
  if (phase === "failed") {
    return (
      <>
        <p className="progress" data-tone="failed" role="alert">
          Training failed. {failureAdvice(job?.error)}
        </p>
        {status.has_content ? <p className="hint">Your agent still answers from its last successful training.</p> : null}
      </>
    );
  }
  if (phase === "ready") {
    const pages = job?.pages;
    return (
      <p className="progress" data-tone="ready" role="status">
        {pages ? `Ready. Learned from ${pages} ${pages === 1 ? "page" : "pages"}.` : "Ready."}
      </p>
    );
  }
  return (
    <p className="hint" role="status">
      Training usually takes a few minutes. Start with 5 pages for a quick test.
    </p>
  );
}

type Row = { key: number; value: string };

function useAddressRows(seedUrls: string[]) {
  const toRows = (urls: string[]): Row[] => (urls.length ? urls : [""]).map((value, key) => ({ key, value }));
  const saved = seedUrls.join("\n");
  const [seen, setSeen] = useState(saved);
  const [rows, setRows] = useState(() => toRows(seedUrls));
  if (seen !== saved) {
    setSeen(saved);
    setRows(toRows(seedUrls));
  }
  return {
    rows,
    add: () => setRows((now) => [...now, { key: Math.max(...now.map((row) => row.key)) + 1, value: "" }]),
    remove: (key: number) => setRows((now) => now.filter((row) => row.key !== key)),
    change: (key: number, value: string) =>
      setRows((now) => now.map((row) => (row.key === key ? { ...row, value } : row))),
  };
}

function TrainForm({ me, status, phase }: { me: Me; status: Status; phase: Phase }) {
  const [state, submit, pending] = useActionState<FormState, FormData>(trainAction, {});
  const [confirming, setConfirming] = useState(false);
  const [maxPages, setMaxPages] = useState(25);
  const { rows, add, remove, change } = useAddressRows(me.seed_urls);
  const busy = pending || isActive(status.latest_job);

  function onSubmit(event: React.FormEvent<HTMLFormElement>) {
    // Submitted by hand so React does not reset the fields afterwards.
    event.preventDefault();
    if (busy) return;
    if (status.has_content && !confirming) {
      setConfirming(true);
      return;
    }
    setConfirming(false);
    const data = new FormData(event.currentTarget);
    startTransition(() => submit(data));
  }

  return (
    <form onSubmit={onSubmit}>
      <section className="step" data-done={status.has_content} aria-labelledby="step-pages">
        <h2 id="step-pages">
          <span className="step-number">1</span>
          Pages to learn from
        </h2>
        <p className="hint">Your agent answers only from these pages and the pages they link to on the same site.</p>
        {rows.map((row, index) => (
          <div className="url-row" key={row.key}>
            <input
              name="url"
              className="input"
              inputMode="url"
              autoComplete="url"
              aria-label={`Page address ${index + 1}`}
              placeholder="yourcompany.com/help"
              value={row.value}
              onChange={(event) => change(row.key, event.target.value)}
              disabled={busy}
            />
            {rows.length > 1 ? (
              <button
                type="button"
                className="btn btn-quiet"
                aria-label={`Remove page address ${index + 1}`}
                onClick={() => remove(row.key)}
                disabled={busy}
              >
                Remove
              </button>
            ) : null}
          </div>
        ))}
        <div className="row">
          <button type="button" className="btn" onClick={add} disabled={busy || rows.length >= me.max_sources}>
            Add address
          </button>
          <span className="hint">
            {rows.length} of {me.max_sources} used
          </span>
        </div>
      </section>

      <section className="step" data-done={phase === "ready"} aria-labelledby="step-train">
        <h2 id="step-train">
          <span className="step-number">2</span>
          Train your agent
        </h2>
        <div className="train-row">
          <div className="field">
            <label htmlFor="max_pages">Pages per address</label>
            <select
              id="max_pages"
              name="max_pages"
              className="input"
              value={maxPages}
              onChange={(event) => setMaxPages(Number(event.target.value))}
              disabled={busy}
            >
              {PAGE_CHOICES.map((choice) => (
                <option key={choice.value} value={choice.value}>
                  {choice.label}
                </option>
              ))}
            </select>
          </div>
          {confirming ? null : (
            <button key="train" type="submit" className="btn btn-primary" disabled={busy}>
              {busy ? "Training…" : "Train agent"}
            </button>
          )}
        </div>
        {confirming ? (
          <div className="confirm" role="group" aria-label="Confirm training">
            <p>Training again replaces everything your agent knows now.</p>
            <div className="train-row">
              <button key="replace" type="submit" className="btn btn-primary">
                Replace and train
              </button>
              <button type="button" className="btn" autoFocus onClick={() => setConfirming(false)}>
                Cancel
              </button>
            </div>
          </div>
        ) : null}
        {state.error ? (
          <p className="form-error" role="alert">
            {state.error}
          </p>
        ) : null}
        <Progress phase={phase} status={status} />
      </section>
    </form>
  );
}

function Snippet({ tenantId, origin, unlocked }: { tenantId: string; origin: string; unlocked: boolean }) {
  const code = useRef<HTMLPreElement>(null);
  const [copied, setCopied] = useState("");
  const snippet = `<script src="${origin}/embed.js" data-tenant="${tenantId}" async></script>`;

  async function copy() {
    try {
      await navigator.clipboard.writeText(snippet);
      setCopied("Copied");
    } catch {
      if (code.current) window.getSelection()?.selectAllChildren(code.current);
      setCopied("Press Ctrl+C to copy the selected code.");
    }
  }

  return (
    <section className="step" data-locked={!unlocked} aria-labelledby="step-embed">
      <h2 id="step-embed">
        <span className="step-number">3</span>
        Add it to your website
      </h2>
      {unlocked ? (
        <>
          <pre ref={code} className="snippet" translate="no">
            {snippet}
          </pre>
          <div className="train-row">
            <button type="button" className="btn btn-primary" onClick={() => void copy()}>
              Copy snippet
            </button>
            <a className="btn" href={`/demo?tenant=${tenantId}`} target="_blank" rel="noreferrer">
              Open sample page
            </a>
            <span className="hint" aria-live="polite">
              {copied}
            </span>
          </div>
          <p className="hint">
            Paste it just before <code translate="no">&lt;/body&gt;</code> on any page. Your site needs HTTPS for the
            microphone to work.
          </p>
        </>
      ) : (
        <p className="hint">Your snippet appears here once training finishes.</p>
      )}
    </section>
  );
}

function AgentPanel({ tenantId, status }: { tenantId: string; status: Status }) {
  const learning = isActive(status.latest_job);
  const state = status.has_content ? "awake" : learning ? "learning" : "asleep";
  return (
    <aside className="stage" data-state={state} aria-label="Your agent">
      {state === "awake" ? (
        <VoiceWidget tenantId={tenantId} inline />
      ) : (
        <div className="stage-rest">
          <VoiceLine flat={state === "asleep"} moving={learning} />
          <h2>{learning ? "Your agent is learning" : "Your agent is asleep"}</h2>
          <p>
            {learning
              ? "It wakes up here when training finishes."
              : "Train it and it wakes up here, ready to talk before you add it to your website."}
          </p>
        </div>
      )}
    </aside>
  );
}

export function Dashboard({ me, origin }: { me: Me; origin: string }) {
  const { status, unreachable } = useTrainingStatus(me);
  const phase = phaseOf(status);
  return (
    <>
      <header className="bar">
        <p className="brand" translate="no">
          {me.company_name}
        </p>
        <div className="account">
          <span className="account-email" translate="no">
            {me.email}
          </span>
          <form action={logoutAction}>
            <button type="submit" className="btn btn-quiet">
              Sign out
            </button>
          </form>
        </div>
      </header>
      <main className="board">
        <h1 className="sr-only">Set up your voice agent</h1>
        {unreachable ? (
          <p className="banner" role="alert">
            We can’t reach the server. Trying again.
          </p>
        ) : null}
        <div className="sheet">
          <TrainForm me={me} status={status} phase={phase} />
          <Snippet tenantId={me.tenant_id} origin={origin} unlocked={status.has_content} />
        </div>
        <AgentPanel tenantId={me.tenant_id} status={status} />
      </main>
    </>
  );
}
