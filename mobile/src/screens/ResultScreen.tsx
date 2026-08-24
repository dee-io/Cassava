/** Figure 3.6 (c) - result screen. */

import type { NativeStackScreenProps } from "@react-navigation/native-stack";
import React, { useMemo } from "react";
import { Alert, Image, ScrollView, Share, StyleSheet, Text, View } from "react-native";

import { AppHeader } from "@/components/AppHeader";
import { ConfidenceBar } from "@/components/ConfidenceBar";
import { PrimaryButton } from "@/components/PrimaryButton";
import { SHOW_ALL_PROBABILITIES, TARGET_LATENCY_MS } from "@/config";
import { LOW_CONFIDENCE_THRESHOLD, getDisease } from "@/constants/diseases";
import type { RootStackParamList } from "@/navigation";
import { formatReport } from "@/services/report";
import { ranked } from "@/services/softmax";
import { colors, radius, spacing, typography } from "@/theme";

type Props = NativeStackScreenProps<RootStackParamList, "Result">;

export function ResultScreen({ navigation, route }: Props): React.JSX.Element {
  const { record } = route.params;
  const disease = getDisease(record.code);
  const uncertain = record.confidence < LOW_CONFIDENCE_THRESHOLD;

  const accent = disease.healthy ? colors.healthy : colors.danger;
  const surface = disease.healthy ? colors.healthySurface : colors.dangerSurface;
  const distribution = useMemo(() => ranked(record.probabilities), [record.probabilities]);

  const handleShare = async () => {
    try {
      await Share.share({ message: formatReport(record) });
    } catch (error) {
      Alert.alert(
        "Could not share report",
        error instanceof Error ? error.message : String(error),
      );
    }
  };

  return (
    <View style={styles.container}>
      <AppHeader />
      <ScrollView contentContainerStyle={styles.content}>
        <View style={[styles.verdict, { backgroundColor: surface, borderColor: accent }]}>
          <Text style={[styles.verdictTitle, { color: accent }]}>
            {disease.healthy ? "✅ No Disease Detected" : "⚠ Disease Detected"}
          </Text>
          <Text style={[styles.verdictSubtitle, { color: accent }]}>
            {disease.healthy ? disease.label : `${record.code} — ${disease.label}`}
          </Text>
        </View>

        {record.demo ? (
          <Text style={styles.demoNote}>
            Demo mode — this is placeholder output, not a diagnosis.
          </Text>
        ) : null}

        <Image
          source={{ uri: record.imageUri }}
          style={styles.thumbnail}
          resizeMode="cover"
          accessibilityLabel="The analysed cassava leaf"
        />

        <Text style={styles.metricLabel}>Confidence Score</Text>
        <Text style={[styles.confidence, { color: accent }]}>
          {(record.confidence * 100).toFixed(1)}%
        </Text>
        <ConfidenceBar value={record.confidence} color={accent} />

        {uncertain ? (
          <Text style={styles.uncertain}>
            Confidence is low. Re-photograph the leaf in even daylight, filling the
            frame with a single leaf, or ask an extension officer to confirm.
          </Text>
        ) : null}

        <Text style={styles.sectionTitle}>Symptoms observed</Text>
        {disease.symptoms.map((symptom) => (
          <Text key={symptom} style={styles.bullet}>
            • {symptom}
          </Text>
        ))}

        {SHOW_ALL_PROBABILITIES ? (
          <>
            <Text style={styles.sectionTitle}>All class probabilities</Text>
            {distribution.map((entry) => (
              <View key={entry.code} style={styles.probabilityRow}>
                <Text style={styles.probabilityCode}>{entry.code}</Text>
                <View style={styles.probabilityBar}>
                  <ConfidenceBar
                    value={entry.probability}
                    color={entry.code === record.code ? accent : colors.textMuted}
                    height={8}
                  />
                </View>
                <Text style={styles.probabilityValue}>
                  {(entry.probability * 100).toFixed(1)}%
                </Text>
              </View>
            ))}
          </>
        ) : null}

        <PrimaryButton
          label="View Treatment Guide"
          icon="📋"
          onPress={() => navigation.navigate("Treatment", { record })}
        />
        <PrimaryButton
          label="Share / Save Report"
          icon="📤"
          variant="secondary"
          onPress={() => void handleShare()}
        />
        <PrimaryButton
          label="Scan another leaf"
          icon="🔄"
          variant="secondary"
          onPress={() => navigation.popToTop()}
        />

        <Text style={styles.latency}>
          Inference time: {record.latencyMs} ms
          {record.latencyMs > TARGET_LATENCY_MS
            ? ` (above the ${TARGET_LATENCY_MS} ms target)`
            : ""}
        </Text>
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.background },
  content: { padding: spacing.lg, paddingBottom: spacing.xl },
  verdict: {
    borderWidth: 1,
    borderRadius: radius.md,
    padding: spacing.md,
    alignItems: "center",
  },
  verdictTitle: { ...typography.heading },
  verdictSubtitle: { ...typography.caption, marginTop: spacing.xs, textAlign: "center" },
  demoNote: {
    ...typography.caption,
    color: colors.warning,
    textAlign: "center",
    marginTop: spacing.sm,
  },
  thumbnail: {
    width: "100%",
    aspectRatio: 1,
    borderRadius: radius.md,
    marginTop: spacing.md,
    backgroundColor: colors.border,
  },
  metricLabel: {
    ...typography.caption,
    color: colors.textMuted,
    textAlign: "center",
    marginTop: spacing.lg,
  },
  confidence: { ...typography.title, textAlign: "center", marginBottom: spacing.sm },
  uncertain: {
    ...typography.caption,
    color: colors.warning,
    backgroundColor: colors.warningSurface,
    borderRadius: radius.sm,
    padding: spacing.md,
    marginTop: spacing.md,
  },
  sectionTitle: {
    ...typography.subheading,
    color: colors.text,
    marginTop: spacing.lg,
    marginBottom: spacing.sm,
  },
  bullet: { ...typography.body, color: colors.text, marginBottom: spacing.xs },
  probabilityRow: {
    flexDirection: "row",
    alignItems: "center",
    marginBottom: spacing.sm,
  },
  probabilityCode: { ...typography.caption, color: colors.text, width: 62 },
  probabilityBar: { flex: 1, marginHorizontal: spacing.sm },
  probabilityValue: {
    ...typography.caption,
    color: colors.textMuted,
    width: 52,
    textAlign: "right",
  },
  latency: {
    ...typography.caption,
    color: colors.textMuted,
    textAlign: "center",
    marginTop: spacing.md,
  },
});
