import React from "react";
import { StyleSheet, Text, View } from "react-native";

import { colors, spacing, typography } from "@/theme";

export function BulletRow({
  text,
  tint = colors.primary,
}: {
  text: string;
  tint?: string;
}): React.JSX.Element {
  return (
    <View style={styles.row}>
      <View style={[styles.dot, { backgroundColor: tint }]} />
      <Text style={styles.text}>{text}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: "row", gap: spacing.md, marginBottom: spacing.md },
  dot: { width: 5, height: 5, borderRadius: 3, marginTop: 8 },
  text: { ...typography.body, color: colors.text, flex: 1 },
});
