import { VoiceLine } from "./voice-line";

export function AuthShell({ children }: { children: React.ReactNode }) {
  return (
    <main className="auth">
      <div className="auth-side">
        <p>A voice on your website that answers from your own pages.</p>
        <VoiceLine />
      </div>
      <div className="auth-main">{children}</div>
    </main>
  );
}
