import { Ionicons } from "@expo/vector-icons";
import React from "react";
import { ActivityIndicator, Pressable, StyleSheet, Text } from "react-native";

import { colors, radius, spacing, typography } from "@/theme";

interface Props {
  label: string;
  onPress: () => void;
  icon?: React.ComponentProps<typeof Ionicons>["name"];
  variant?: "primary" | "secondary";
  disabled?: boolean;
  busy?: boolean;
}

export function ActionButton({
  label,
  onPress,
  icon,
  variant = "primary",
  disabled = false,
  busy = false,
}: Props): React.JSX.Element {
  const isPrimary = variant === "primary";
  const inactive = disabled || busy;
  const tint = isPrimary ? colors.textInverse : colors.text;

  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={label}
      accessibilityState={{ disabled: inactive, busy }}
      disabled={inactive}
      onPress={onPress}
      style={({ pressed }) => [
        styles.button,
        isPrimary ? styles.primary : styles.secondary,
        pressed && (isPrimary ? styles.primaryPressed : styles.secondaryPressed),
        inactive && styles.inactive,
      ]}
    >
      {busy ? (
        <ActivityIndicator color={tint} size="small" />
      ) : icon ? (
        <Ionicons name={icon} size={20} color={tint} />
      ) : null}
      <Text style={[styles.label, { color: tint }]}>{label}</Text>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  button: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    gap: spacing.sm,
    borderRadius: radius.md,
    paddingVertical: spacing.lg,
    paddingHorizontal: spacing.xl,
  },
  primary: { backgroundColor: colors.primary },
  primaryPressed: { backgroundColor: colors.primaryPressed },
  secondary: {
    backgroundColor: colors.surface,
    borderWidth: 1,
    borderColor: colors.borderStrong,
  },
  secondaryPressed: { backgroundColor: colors.primaryTint },
  inactive: { opacity: 0.5 },
  label: { ...typography.subheading, fontSize: 16 },
});
