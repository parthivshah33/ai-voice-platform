// One wave period is 80 units wide, so shifting by 80 loops without a jump.
const WAVE = `M-80 28 ${"q10 -18 20 0 t20 0 q10 -8 20 0 t20 0 ".repeat(8)}`;

export function VoiceLine({ flat = false, moving = false }: { flat?: boolean; moving?: boolean }) {
  return (
    <svg
      className="voice-line"
      data-moving={moving}
      viewBox="0 0 320 56"
      preserveAspectRatio="none"
      aria-hidden="true"
    >
      <path d={flat ? "M0 28 H320" : WAVE} />
    </svg>
  );
}
