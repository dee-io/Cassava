import React from "react";
import { StyleSheet, Text, View } from "react-native";

import { colors, radius, spacing, typography } from "@/theme";

/**
 * Shown whenever predictions come from the demo backend rather than a trained
 * model. Without it a reviewer could mistake placeholder output for a real
 * diagnosis, which is exactly the failure this system exists to prevent.
 */
export function DemoBanner(): React.JSX.Element {
  return (
    <View style={styles.banner} accessibilityRole="alert">
      <Text style={styles.title}>Demo mode — no trained model bundled</Text>
      <Text style={styles.body}>
        Results below are placeholders, not diagnoses. Train the model and run{" "}
        <Text style={styles.code}>export_tflite.py</Text> to enable real detection.
      </Text>
    </View>
  );
}

const styles = StyleSheet.create({
  banner: {
    backgroundColor: colors.warningSurface,
    borderLeftWidth: 4,
    borderLeftColor: colors.warning,
    borderRadius: radius.sm,
    padding: spacing.md,
    marginBottom: spacing.md,
  },
  title: { ...typography.caption, fontWeight: "700", color: colors.warning },
  body: { ...typography.caption, color: colors.text, marginTop: spacing.xs },
  code: { fontFamily: "monospace" },
});
