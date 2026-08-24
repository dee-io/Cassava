import React from "react";
import { StyleSheet, Text, View } from "react-native";

import { URGENCY_LABEL, type Urgency } from "@/constants/diseases";
import { colors, radius, spacing, typography } from "@/theme";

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

export function UrgencyBadge({ urgency }: { urgency: Urgency }): React.JSX.Element {
  const tone = TONE[urgency];
  return (
    <View style={[styles.badge, { backgroundColor: tone.surface }]}>
      <Text style={[styles.label, { color: tone.ink }]}>
        {URGENCY_LABEL[urgency].toUpperCase()}
      </Text>
    </View>
  );
}

const styles = StyleSheet.create({
  badge: {
    alignSelf: "flex-start",
    borderRadius: radius.sm,
    paddingHorizontal: spacing.sm,
    paddingVertical: spacing.xs,
  },
  label: { ...typography.overline },
});
