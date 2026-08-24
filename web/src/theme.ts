/**
 * Visual tokens for the web client.
 *
 * These are the same values as `mobile/src/theme.ts`, so the two clients of the
 * same model look like one system. The canonical copy for styling purposes is
 * the `--cg-*` custom property block in `src/styles/global.css`; this module
 * exists for the handful of places that need a colour in JavaScript (chart
 * bars, urgency tints, the theme-color meta tag).
 */

export const colors = {
  /** Deep forest green — headers, primary actions, active tab. */
  primary: "#0F3D2E",
  primaryPressed: "#0A2C21",
  primaryTint: "#E6EFEA",

  background: "#F7F9F7",
  surface: "#FFFFFF",
  border: "#E2E8E3",
  borderStrong: "#CBD5CE",

  text: "#12211B",
  textMuted: "#5F6F67",
  textInverse: "#FFFFFF",

  /** Semantic state — separate from the brand green. */
  healthy: "#1E7A4D",
  healthySurface: "#E6F4EC",
  danger: "#B3261E",
  dangerSurface: "#FBE9E7",
  warning: "#A06800",
  warningSurface: "#FDF3E2",
  info: "#1B5E9E",
  infoSurface: "#E8F1FA",

  track: "#E8EDE9",
} as const;
