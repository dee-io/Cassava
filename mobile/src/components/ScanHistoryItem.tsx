import React from "react";
import { Pressable, StyleSheet, Text } from "react-native";

import { getDisease } from "@/constants/diseases";
import type { ScanRecord } from "@/services/types";
import { colors, radius, spacing, typography } from "@/theme";

interface Props {
  record: ScanRecord;
  onPress: (record: ScanRecord) => void;
}

export function ScanHistoryItem({ record, onPress }: Props): React.JSX.Element {
  const disease = getDisease(record.code);
  const surface = disease.healthy ? colors.healthySurface : colors.dangerSurface;
  const accent = disease.healthy ? colors.healthy : colors.danger;

  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={`${disease.label}, ${(record.confidence * 100).toFixed(1)} percent confidence`}
      onPress={() => onPress(record)}
      style={({ pressed }) => [
        styles.row,
        { backgroundColor: surface },
        pressed && styles.pressed,
      ]}
    >
      <Text style={[styles.code, { color: accent }]} numberOfLines={1}>
        {disease.healthy ? "Healthy" : record.code}
      </Text>
      <Text style={styles.confidence}>{(record.confidence * 100).toFixed(1)}%</Text>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  row: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    paddingVertical: spacing.md,
    paddingHorizontal: spacing.md,
    borderRadius: radius.sm,
    marginBottom: spacing.sm,
  },
  code: { ...typography.body, fontWeight: "600", flexShrink: 1 },
  confidence: { ...typography.body, color: colors.textMuted, marginLeft: spacing.sm },
  pressed: { opacity: 0.8 },
});
