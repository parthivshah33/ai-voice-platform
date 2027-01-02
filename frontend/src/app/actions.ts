"use server";

import { revalidatePath } from "next/cache";
import { redirect } from "next/navigation";

import { ApiRequestError, apiRequest, type Session } from "@/lib/api";
import { endSession, sessionToken, startSession, visitorIp } from "@/lib/session";

export type FormState = {
  /** A message for the whole form. */
  error?: string;
  /** Messages shown beside a field, keyed by input name. */
  fields?: Record<string, string>;
  /** What was typed, so a failed submit keeps it. Passwords are never returned. */
  values?: Record<string, string>;
};

const FIELD_HELP: Record<string, string> = {
  company_name: "Enter your company name.",
  website_url: "Enter your website address.",
  email: "Enter a valid email address.",
  password: "Use at least 10 characters.",
};

function explain(error: unknown): Pick<FormState, "error" | "fields"> {
  if (!(error instanceof ApiRequestError)) throw error;
  switch (error.code) {
    case "email_taken":
      return { fields: { email: "That email already has an account. Sign in instead." } };
    case "access_code_invalid":
      return { fields: { access_code: "That access code is not correct." } };
    case "invalid_login":
      return { error: "The email or password is not correct." };
    case "rate_limited":
      return { error: "Too many attempts. Wait a minute, then try again." };
    case "unreachable":
      return { error: "We can’t reach the server. Try again in a moment." };
    case "invalid_request": {
      const names = Object.keys(FIELD_HELP).filter((name) => error.message.includes(`${name}:`));
      return names.length
        ? { fields: Object.fromEntries(names.map((name) => [name, FIELD_HELP[name]])) }
        : { error: "Check what you typed and try again." };
    }
    default:
      return { error: error.message };
  }
}

function read(formData: FormData, name: string) {
  return String(formData.get(name) ?? "").trim();
}

export async function signupAction(_previous: FormState, formData: FormData): Promise<FormState> {
  const values = {
    company_name: read(formData, "company_name"),
    website_url: read(formData, "website_url"),
    email: read(formData, "email"),
    access_code: read(formData, "access_code"),
  };
  try {
    const session = await apiRequest<Session>("/v1/auth/signup", {
      method: "POST",
      clientIp: await visitorIp(),
      body: {
        ...values,
        access_code: values.access_code || null,
        password: String(formData.get("password") ?? ""),
      },
    });
    await startSession(session.token, session.expires_at);
  } catch (error) {
    if (error instanceof ApiRequestError && error.code === "unsafe_url") {
      return {
        values,
        fields: { website_url: "We couldn’t reach that address. Use a public website, like yourcompany.com." },
      };
    }
    return { values, ...explain(error) };
  }
  redirect("/");
}

export async function loginAction(_previous: FormState, formData: FormData): Promise<FormState> {
  const values = { email: read(formData, "email") };
  try {
    const session = await apiRequest<Session>("/v1/auth/login", {
      method: "POST",
      clientIp: await visitorIp(),
      body: { ...values, password: String(formData.get("password") ?? "") },
    });
    await startSession(session.token, session.expires_at);
  } catch (error) {
    return { values, ...explain(error) };
  }
  redirect("/");
}

export async function logoutAction() {
  const token = await sessionToken();
  if (token) {
    // The cookie is cleared even when the server cannot be told.
    await apiRequest("/v1/auth/logout", { method: "POST", token }).catch(() => {});
  }
  await endSession();
  redirect("/login");
}

/** Save the page addresses, then queue a training job. */
export async function trainAction(_previous: FormState, formData: FormData): Promise<FormState> {
  const token = await sessionToken();
  if (!token) redirect("/login");

  const urls = formData
    .getAll("url")
    .map((value) => String(value).trim())
    .filter(Boolean);
  if (!urls.length) return { error: "Add at least one page address." };

  let signedOut = false;
  try {
    await apiRequest("/v1/sources", { method: "PUT", token, body: { urls } });
    await apiRequest("/v1/ingestions", {
      method: "POST",
      token,
      body: { max_pages: Number(formData.get("max_pages")) || 25 },
    });
  } catch (error) {
    if (!(error instanceof ApiRequestError)) throw error;
    if (error.status === 401) {
      signedOut = true;
    } else if (error.code === "unsafe_url") {
      return {
        error: "One of those addresses can’t be reached or isn’t a public website. Check them and try again.",
      };
    } else if (error.code === "job_active") {
      return { error: "Training is already running." };
    } else {
      return explain(error);
    }
  }
  if (signedOut) redirect("/login");
  revalidatePath("/");
  return {};
}
