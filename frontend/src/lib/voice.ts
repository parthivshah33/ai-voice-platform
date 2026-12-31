export function voiceOrigin() {
  return (process.env.NEXT_PUBLIC_VOICE_ORIGIN || "http://localhost:7860").replace(/\/$/, "");
}
