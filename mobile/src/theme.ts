/** Visual tokens for CassavaGuard, matching the interface concept in Figure 3.6. */

export const colors = {
  header: "#14375e",
  primary: "#0f6b45",
  primaryDark: "#0d3b2e",
  secondary: "#1b4f7e",
  danger: "#b3261e",
  dangerSurface: "#fdecea",
  warning: "#8a6100",
  warningSurface: "#fff6e0",
  healthy: "#0f6b45",
  healthySurface: "#e6f4ec",
  background: "#f4f7fb",
  surface: "#ffffff",
  border: "#dbe3ec",
  text: "#132030",
  textMuted: "#5d6b7c",
  textInverse: "#ffffff",
  track: "#dfe6ee",
} as const;

export const spacing = {
  xs: 4,
  sm: 8,
  md: 16,
  lg: 24,
  xl: 32,
} as const;

export const radius = {
  sm: 8,
  md: 12,
  lg: 20,
  pill: 999,
} as const;

export const typography = {
  title: { fontSize: 26, fontWeight: "700" },
  heading: { fontSize: 20, fontWeight: "700" },
  subheading: { fontSize: 16, fontWeight: "600" },
  body: { fontSize: 15, fontWeight: "400" },
  caption: { fontSize: 13, fontWeight: "400" },
} as const;
