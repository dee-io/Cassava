/** Tab 2 — every scan taken on this phone. */

import { Ionicons } from "@expo/vector-icons";
import { useFocusEffect, useNavigation } from "@react-navigation/native";
import type { NativeStackNavigationProp } from "@react-navigation/native-stack";
import React, { useCallback, useState } from "react";
import { Alert, Pressable, ScrollView, StyleSheet, Text, View } from "react-native";

import { ScanRow } from "@/components/ScanRow";
import { ScreenHeader } from "@/components/ScreenHeader";
import type { RootStackParamList } from "@/navigation";
import { clearHistory, loadHistory, summarise } from "@/services/history";
import type { ScanRecord } from "@/services/types";
import { colors, elevation, radius, spacing, typography } from "@/theme";

export function HistoryScreen(): React.JSX.Element {
  const navigation = useNavigation<NativeStackNavigationProp<RootStackParamList>>();
  const [history, setHistory] = useState<ScanRecord[]>([]);

  const refresh = useCallback(() => {
    let active = true;
    void loadHistory().then((records) => {
      if (active) setHistory(records);
    });
    return () => {
      active = false;
    };
  }, []);

  useFocusEffect(refresh);

  const stats = summarise(history);

  const confirmClear = () => {
    Alert.alert("Clear all scans?", "This cannot be undone.", [
      { text: "Cancel", style: "cancel" },
      {
        text: "Clear all",
        style: "destructive",
        onPress: () => {
          void clearHistory().then(() => setHistory([]));
        },
      },
    ]);
  };

  return (
    <View style={styles.container}>
      <ScreenHeader title="History" />
      <ScrollView contentContainerStyle={styles.content}>
        <View style={styles.stats}>
          <Stat value={stats.total} label="Scans" />
          <Stat value={stats.healthy} label="Healthy" tint={colors.healthy} />
          <Stat value={stats.diseased} label="Diseased" tint={colors.danger} />
        </View>

        {history.length > 0 ? (
          <Pressable
            accessibilityRole="button"
            accessibilityLabel="Clear all scans"
            hitSlop={8}
            onPress={confirmClear}
            style={({ pressed }) => [styles.clear, pressed && { opacity: 0.6 }]}
          >
            <Ionicons name="trash-outline" size={15} color={colors.danger} />
            <Text style={styles.clearLabel}>Clear all</Text>
          </Pressable>
        ) : null}

        {history.length === 0 ? (
          <View style={styles.empty}>
            <Ionicons name="leaf-outline" size={34} color={colors.borderStrong} />
            <Text style={styles.emptyTitle}>No scans yet</Text>
            <Text style={styles.emptyBody}>
              Scans you take are saved here on the phone, so you can compare a plant
              against how it looked last week.
            </Text>
          </View>
        ) : (
          history.map((record) => (
            <ScanRow
              key={record.id}
              record={record}
              onPress={(selected) => navigation.navigate("Diagnosis", { record: selected })}
            />
          ))
        )}
      </ScrollView>
    </View>
  );
}

function Stat({
  value,
  label,
  tint = colors.text,
}: {
  value: number;
  label: string;
  tint?: string;
}): React.JSX.Element {
  return (
    <View style={styles.stat}>
      <Text style={[styles.statValue, { color: tint }]}>{value}</Text>
      <Text style={styles.statLabel}>{label}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.background },
  content: { padding: spacing.lg, paddingBottom: spacing.xxl },
  stats: {
    flexDirection: "row",
    backgroundColor: colors.surface,
    borderWidth: 1,
    borderColor: colors.border,
    borderRadius: radius.lg,
    paddingVertical: spacing.lg,
    marginBottom: spacing.md,
    ...elevation.card,
  },
  stat: { flex: 1, alignItems: "center" },
  statValue: { ...typography.display, fontVariant: ["tabular-nums"] },
  statLabel: { ...typography.caption, color: colors.textMuted },
  clear: {
    flexDirection: "row",
    alignItems: "center",
    gap: spacing.xs,
    alignSelf: "flex-end",
    paddingVertical: spacing.sm,
    marginBottom: spacing.sm,
  },
  clearLabel: { ...typography.caption, color: colors.danger },
  empty: { alignItems: "center", paddingVertical: spacing.xxl, gap: spacing.sm },
  emptyTitle: { ...typography.heading, color: colors.text },
  emptyBody: {
    ...typography.caption,
    color: colors.textMuted,
    textAlign: "center",
    maxWidth: 280,
  },
});
