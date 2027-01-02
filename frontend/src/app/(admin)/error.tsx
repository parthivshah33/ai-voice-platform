"use client";

export default function AdminError({ retry }: { error: Error; retry: () => void }) {
  return (
    <main className="loading" role="alert">
      <p>We can’t reach the server right now. Your account and agent are unchanged.</p>
      <button type="button" className="btn btn-primary" onClick={() => retry()}>
        Try again
      </button>
    </main>
  );
}
