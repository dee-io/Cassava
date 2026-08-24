import { Ionicons } from "@expo/vector-icons";
import React from "react";
import { StyleSheet, Text, View } from "react-native";

import { colors, spacing, typography } from "@/theme";

export function TipRow({ text }: { text: string }): React.JSX.Element {
  return (
    <View style={styles.row}>
      <Ionicons name="checkmark-circle" size={18} color={colors.healthy} />
      <Text style={styles.text}>{text}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: "row", gap: spacing.md, marginBottom: spacing.md },
  text: { ...typography.caption, color: colors.text, flex: 1 },
});
