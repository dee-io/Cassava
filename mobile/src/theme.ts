/** Visual tokens for CassavaGuard. */

export const colors = {
  /** Deep forest green — headers, primary actions, active tab. */
  primary: "#0F3D2E",
  primaryPressed: "#0A2C21",
  primaryTint: "#E6EFEA",

  /** Screen and card surfaces. */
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
  overlay: "rgba(9, 24, 18, 0.45)",
} as const;

export const spacing = {
  xs: 4,
  sm: 8,
  md: 12,
  lg: 16,
  xl: 24,
  xxl: 32,
} as const;

export const radius = {
  sm: 8,
  md: 12,
  lg: 16,
  pill: 999,
} as const;

export const typography = {
  display: { fontSize: 28, fontWeight: "700", lineHeight: 34 },
  title: { fontSize: 20, fontWeight: "700" },
  heading: { fontSize: 17, fontWeight: "700" },
  subheading: { fontSize: 15, fontWeight: "600" },
  body: { fontSize: 15, fontWeight: "400", lineHeight: 21 },
  caption: { fontSize: 13, fontWeight: "400", lineHeight: 18 },
  overline: { fontSize: 11, fontWeight: "700", letterSpacing: 0.6 },
} as const;

/** Shadow that reads on both iOS and Android. */
export const elevation = {
  card: {
    shadowColor: "#0B1F17",
    shadowOpacity: 0.05,
    shadowRadius: 8,
    shadowOffset: { width: 0, height: 2 },
    elevation: 2,
  },
} as const;
