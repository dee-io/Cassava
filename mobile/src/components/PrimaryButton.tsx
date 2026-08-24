import React from "react";
import { ActivityIndicator, Pressable, StyleSheet, Text, View } from "react-native";

import { colors, radius, spacing, typography } from "@/theme";

interface Props {
  label: string;
  icon?: string;
  onPress: () => void;
  variant?: "primary" | "secondary";
  disabled?: boolean;
  busy?: boolean;
}

export function PrimaryButton({
  label,
  icon,
  onPress,
  variant = "primary",
  disabled = false,
  busy = false,
}: Props): React.JSX.Element {
  const background = variant === "primary" ? colors.primary : colors.secondary;
  const inactive = disabled || busy;

  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={label}
      accessibilityState={{ disabled: inactive, busy }}
      disabled={inactive}
      onPress={onPress}
      style={({ pressed }) => [
        styles.button,
        { backgroundColor: background },
        pressed && styles.pressed,
        inactive && styles.disabled,
      ]}
    >
      <View style={styles.content}>
        {busy ? (
          <ActivityIndicator color={colors.textInverse} style={styles.icon} />
        ) : icon ? (
          <Text style={styles.icon}>{icon}</Text>
        ) : null}
        <Text style={styles.label}>{label}</Text>
      </View>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  button: {
    borderRadius: radius.md,
    paddingVertical: spacing.md,
    paddingHorizontal: spacing.lg,
    marginVertical: spacing.sm,
  },
  content: { flexDirection: "row", alignItems: "center", justifyContent: "center" },
  icon: { fontSize: 18, marginRight: spacing.sm, color: colors.textInverse },
  label: { ...typography.subheading, color: colors.textInverse },
  pressed: { opacity: 0.85 },
  disabled: { opacity: 0.5 },
});
