import type { JSX } from "react";

import { URGENCY_LABEL, type Urgency } from "../constants/diseases";
import { colors } from "../theme";

/** Badge colours encode severity, deliberately separate from the brand green. */
const TONE: Record<Urgency, { surface: string; ink: string }> = {
  "act-now": { surface: colors.dangerSurface, ink: colors.danger },
  "act-soon": { surface: colors.warningSurface, ink: colors.warning },
  monitor: { surface: colors.infoSurface, ink: colors.info },
  none: { surface: colors.healthySurface, ink: colors.healthy },
};

export function urgencyColor(urgency: Urgency): string {
  return TONE[urgency].ink;
}

export function UrgencyBadge({ urgency }: { urgency: Urgency }): JSX.Element {
  const tone = TONE[urgency];
  return (
    <span className="badge" style={{ background: tone.surface, color: tone.ink }}>
      {URGENCY_LABEL[urgency]}
    </span>
  );
}
