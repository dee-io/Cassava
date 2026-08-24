import React from "react";
import { StyleSheet, Text, View, type ViewStyle } from "react-native";

import { colors, elevation, radius, spacing, typography } from "@/theme";

interface Props {
  title?: string;
  children: React.ReactNode;
  style?: ViewStyle;
  /** Coloured rule down the left edge, used by the guide. */
  accent?: string;
}

export function Card({ title, children, style, accent }: Props): React.JSX.Element {
  return (
    <View
      style={[
        styles.card,
        accent ? { borderLeftWidth: 4, borderLeftColor: accent } : null,
        style,
      ]}
    >
      {title ? <Text style={styles.title}>{title}</Text> : null}
      {children}
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    backgroundColor: colors.surface,
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: colors.border,
    padding: spacing.lg,
    ...elevation.card,
  },
  title: { ...typography.heading, color: colors.text, marginBottom: spacing.md },
});
