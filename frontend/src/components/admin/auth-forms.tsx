"use client";

import Link from "next/link";
import { useActionState } from "react";

import { loginAction, signupAction, type FormState } from "@/app/actions";

type FieldProps = React.InputHTMLAttributes<HTMLInputElement> & {
  name: string;
  label: string;
  hint?: string;
  state: FormState;
};

function Field({ name, label, hint, state, ...input }: FieldProps) {
  const error = state.fields?.[name];
  const describedBy = error ? `${name}-error` : hint ? `${name}-hint` : undefined;
  return (
    <div className="field">
      <label htmlFor={name}>{label}</label>
      <input
        id={name}
        name={name}
        className="input"
        defaultValue={state.values?.[name]}
        aria-invalid={error ? true : undefined}
        aria-describedby={describedBy}
        {...input}
      />
      {error ? (
        <p id={`${name}-error`} className="field-error">
          {error}
        </p>
      ) : hint ? (
        <p id={`${name}-hint`} className="hint">
          {hint}
        </p>
      ) : null}
    </div>
  );
}

export function SignupForm({ accessCodeRequired }: { accessCodeRequired: boolean }) {
  const [state, submit, pending] = useActionState(signupAction, {});
  return (
    <form action={submit} className="auth-form">
      <h1>Create your voice agent</h1>
      <Field state={state} name="company_name" label="Company name" autoComplete="organization" required />
      <Field
        state={state}
        name="website_url"
        label="Website"
        hint="The first page your agent learns from."
        inputMode="url"
        autoComplete="url"
        placeholder="yourcompany.com"
        required
      />
      <Field state={state} name="email" label="Email" type="email" autoComplete="email" required />
      <Field
        state={state}
        name="password"
        label="Password"
        hint="At least 10 characters."
        type="password"
        autoComplete="new-password"
        minLength={10}
        required
      />
      {accessCodeRequired ? (
        <Field state={state} name="access_code" label="Access code" autoComplete="off" required />
      ) : null}
      <p className="form-error" role="alert">
        {state.error}
      </p>
      <button type="submit" className="btn btn-primary" disabled={pending}>
        {pending ? "Creating account…" : "Create account"}
      </button>
      <p>
        Already have an account?{" "}
        <Link className="link" href="/login">
          Sign in
        </Link>
      </p>
    </form>
  );
}

export function LoginForm() {
  const [state, submit, pending] = useActionState(loginAction, {});
  return (
    <form action={submit} className="auth-form">
      <h1>Sign in</h1>
      <Field state={state} name="email" label="Email" type="email" autoComplete="email" required />
      <Field
        state={state}
        name="password"
        label="Password"
        type="password"
        autoComplete="current-password"
        required
      />
      <p className="form-error" role="alert">
        {state.error}
      </p>
      <button type="submit" className="btn btn-primary" disabled={pending}>
        {pending ? "Signing in…" : "Sign in"}
      </button>
      <p>
        New here?{" "}
        <Link className="link" href="/signup">
          Create an account
        </Link>
      </p>
    </form>
  );
}
