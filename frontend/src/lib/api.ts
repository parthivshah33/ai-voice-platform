import "server-only";

import type { components } from "./api-types";

type Schemas = components["schemas"];

export type Me = Schemas["MeResponse"];
export type Job = Schemas["IngestionJobRecord"];
export type Session = Schemas["SessionResponse"];
export type AuthOptions = Schemas["AuthOptionsResponse"];
export type WidgetConfig = Schemas["WidgetResponse"];

const API_ORIGIN = (process.env.API_ORIGIN || "http://127.0.0.1:8000").replace(/\/$/, "");

export class ApiRequestError extends Error {
  constructor(
    readonly status: number,
    readonly code: string,
    message: string,
  ) {
    super(message);
  }
}

type Options = {
  method?: "GET" | "POST" | "PUT" | "PATCH";
  token?: string;
  /** Sent as JSON. A string is passed through as it is. */
  body?: unknown;
  /** The visitor's address, used by the API for rate limits. */
  clientIp?: string | null;
};

/** Call the voicerag API from the Next.js server. Throws only when it cannot be reached. */
export async function apiFetch(path: string, options: Options = {}): Promise<Response> {
  const headers = new Headers();
  if (options.token) headers.set("Authorization", `Bearer ${options.token}`);
  if (options.clientIp) headers.set("X-Client-IP", options.clientIp);
  if (options.body !== undefined) headers.set("Content-Type", "application/json");
  try {
    return await fetch(`${API_ORIGIN}${path}`, {
      method: options.method ?? "GET",
      headers,
      body:
        options.body === undefined || typeof options.body === "string"
          ? options.body
          : JSON.stringify(options.body),
      cache: "no-store",
      signal: AbortSignal.timeout(20_000),
    });
  } catch {
    throw new ApiRequestError(0, "unreachable", "The server cannot be reached.");
  }
}

/** Like apiFetch, but returns the JSON body and throws ApiRequestError on a failure status. */
export async function apiRequest<T>(path: string, options: Options = {}): Promise<T> {
  const response = await apiFetch(path, options);
  if (!response.ok) {
    // Every API failure has this shape. FastAPI leaves it out of the OpenAPI spec.
    const body = (await response.json().catch(() => null)) as { error?: { code: string; message: string } } | null;
    throw new ApiRequestError(
      response.status,
      body?.error?.code ?? "request_failed",
      body?.error?.message ?? "The request failed.",
    );
  }
  return (response.status === 204 ? undefined : await response.json()) as T;
}
