import type { CSSProperties, JSX } from "react";

/** One row of the softmax distribution. */
export function ClassBar({
  label,
  value,
  accent,
  lead = false,
}: {
  label: string;
  /** Probability in [0, 1]. */
  value: number;
  accent?: string;
  lead?: boolean;
}): JSX.Element {
  const percent = Math.round(value * 100);
  const style = accent ? ({ "--cg-accent": accent } as CSSProperties) : undefined;
  return (
    <div className={`classbar ${lead ? "classbar--lead" : ""}`} style={style}>
      <span className="classbar__label">{label}</span>
      <span
        className="classbar__track"
        role="progressbar"
        aria-label={label}
        aria-valuenow={percent}
        aria-valuemin={0}
        aria-valuemax={100}
      >
        {/* Sub-1% classes still get a sliver, so "0%" never reads as "absent". */}
        <span className="classbar__fill" style={{ width: `${Math.max(percent, 1)}%` }} />
      </span>
      <span className="classbar__value">{percent}%</span>
    </div>
  );
}
