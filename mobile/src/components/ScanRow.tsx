import { Ionicons } from "@expo/vector-icons";
import React from "react";
import { Image, Pressable, StyleSheet, Text, View } from "react-native";

import { LOW_CONFIDENCE_THRESHOLD, getDisease } from "@/constants/diseases";
import type { ScanRecord } from "@/services/types";
import { colors, radius, spacing, typography } from "@/theme";

interface Props {
  record: ScanRecord;
  onPress: (record: ScanRecord) => void;
}

/** "23 Aug 14:12" — short enough to sit beside the confidence. */
export function formatScanTime(iso: string): string {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "";
  const day = date.getDate();
  const month = date.toLocaleString("en-GB", { month: "short" });
  const time = date.toLocaleTimeString("en-GB", {
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  });
  return `${day} ${month} ${time}`;
}

export function ScanRow({ record, onPress }: Props): React.JSX.Element {
  const disease = getDisease(record.code);
  const uncertain = record.confidence < LOW_CONFIDENCE_THRESHOLD;
  const dot = disease.healthy ? colors.healthy : colors.danger;

  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={`${disease.name}, ${Math.round(record.confidence * 100)} percent, ${formatScanTime(record.scannedAt)}`}
      onPress={() => onPress(record)}
      style={({ pressed }) => [styles.row, pressed && styles.pressed]}
    >
      {record.imageUri ? (
        <Image source={{ uri: record.imageUri }} style={styles.thumb} />
      ) : (
        <View style={[styles.thumb, { backgroundColor: disease.swatch }]} />
      )}

      <View style={styles.body}>
        <View style={styles.titleRow}>
          <View style={[styles.dot, { backgroundColor: dot }]} />
          <Text style={styles.name} numberOfLines={1}>
            {disease.name}
          </Text>
        </View>
        <Text style={styles.meta}>
          {Math.round(record.confidence * 100)}% · {formatScanTime(record.scannedAt)}
        </Text>
        {uncertain ? <Text style={styles.uncertain}>Low confidence</Text> : null}
      </View>

      <Ionicons name="chevron-forward" size={18} color={colors.textMuted} />
    </Pressable>
  );
}

const styles = StyleSheet.create({
  row: {
    flexDirection: "row",
    alignItems: "center",
    gap: spacing.md,
    backgroundColor: colors.surface,
    borderWidth: 1,
    borderColor: colors.border,
    borderRadius: radius.md,
    padding: spacing.md,
    marginBottom: spacing.sm,
  },
  pressed: { backgroundColor: colors.primaryTint },
  thumb: {
    width: 48,
    height: 48,
    borderRadius: radius.sm,
    backgroundColor: colors.track,
  },
  body: { flex: 1, minWidth: 0 },
  titleRow: { flexDirection: "row", alignItems: "center", gap: spacing.sm },
  dot: { width: 8, height: 8, borderRadius: 4 },
  name: { ...typography.subheading, color: colors.text, flexShrink: 1 },
  meta: { ...typography.caption, color: colors.textMuted, marginTop: 2 },
  uncertain: { ...typography.caption, color: colors.warning, marginTop: 2 },
});
