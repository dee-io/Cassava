import React from "react";
import { StyleSheet, Text, View } from "react-native";

import { colors, radius, spacing, typography } from "@/theme";

interface Props {
  label: string;
  value: number;
  /** The winning class is emphasised; the rest recede. */
  emphasis?: boolean;
}

export function ClassBar({ label, value, emphasis = false }: Props): React.JSX.Element {
  const clamped = Math.max(0, Math.min(1, Number.isFinite(value) ? value : 0));

  return (
    <View
      style={styles.row}
      accessibilityRole="progressbar"
      accessibilityLabel={label}
      accessibilityValue={{ min: 0, max: 100, now: Math.round(clamped * 100) }}
    >
      <Text style={[styles.label, emphasis && styles.labelStrong]} numberOfLines={2}>
        {label}
      </Text>
      <View style={styles.track}>
        <View
          style={[
            styles.fill,
            {
              width: `${clamped * 100}%`,
              backgroundColor: emphasis ? colors.primary : colors.borderStrong,
            },
          ]}
        />
      </View>
      <Text style={[styles.value, emphasis && styles.labelStrong]}>
        {Math.round(clamped * 100)}%
      </Text>
    </View>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: "row", alignItems: "center", marginBottom: spacing.md },
  label: { ...typography.caption, color: colors.textMuted, width: 86 },
  labelStrong: { color: colors.text, fontWeight: "700" },
  track: {
    flex: 1,
    height: 8,
    borderRadius: radius.pill,
    backgroundColor: colors.track,
    overflow: "hidden",
    marginHorizontal: spacing.md,
  },
  fill: { height: "100%", borderRadius: radius.pill },
  value: {
    ...typography.caption,
    color: colors.textMuted,
    width: 42,
    textAlign: "right",
  },
});
