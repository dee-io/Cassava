import React from "react";
import { StyleSheet, Text, View } from "react-native";

import { colors, spacing, typography } from "@/theme";

export function AppHeader({ subtitle }: { subtitle?: string }): React.JSX.Element {
  return (
    <View style={styles.header}>
      <Text style={styles.title}>CassavaGuard</Text>
      {subtitle ? <Text style={styles.subtitle}>{subtitle}</Text> : null}
    </View>
  );
}

const styles = StyleSheet.create({
  header: {
    backgroundColor: colors.header,
    paddingVertical: spacing.md,
    paddingHorizontal: spacing.lg,
    alignItems: "center",
  },
  title: {
    ...typography.subheading,
    color: colors.textInverse,
    letterSpacing: 0.3,
  },
  subtitle: {
    ...typography.caption,
    color: "#c3d3e6",
    marginTop: 2,
  },
});
