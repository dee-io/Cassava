/** The verdict for one leaf. */

import type { NativeStackScreenProps } from "@react-navigation/native-stack";
import React, { useMemo } from "react";
import { Alert, Image, ScrollView, Share, StyleSheet, Text, View } from "react-native";

import { ActionButton } from "@/components/ActionButton";
import { BulletRow } from "@/components/BulletRow";
import { Card } from "@/components/Card";
import { ClassBar } from "@/components/ClassBar";
import { ScreenHeader } from "@/components/ScreenHeader";
import { UrgencyBadge, urgencyColor } from "@/components/UrgencyBadge";
import { TARGET_LATENCY_MS } from "@/config";
import { DISEASES, LOW_CONFIDENCE_THRESHOLD, getDisease } from "@/constants/diseases";
import type { RootStackParamList } from "@/navigation";
import { formatReport } from "@/services/report";
import { ranked } from "@/services/softmax";
import { colors, radius, spacing, typography } from "@/theme";

type Props = NativeStackScreenProps<RootStackParamList, "Diagnosis">;

export function DiagnosisScreen({ navigation, route }: Props): React.JSX.Element {
  const { record } = route.params;
  const disease = getDisease(record.code);
  const uncertain = record.confidence < LOW_CONFIDENCE_THRESHOLD;
  const accent = disease.healthy ? colors.healthy : urgencyColor(disease.urgency);
  const distribution = useMemo(() => ranked(record.probabilities), [record.probabilities]);

  const handleShare = async () => {
    try {
      await Share.share({ message: formatReport(record) });
    } catch (error) {
      Alert.alert(
        "Could not share",
        error instanceof Error ? error.message : String(error),
      );
    }
  };

  return (
    <View style={styles.container}>
      <ScreenHeader title="Diagnosis" onBack={() => navigation.goBack()} />
      <ScrollView contentContainerStyle={styles.content}>
        <Image
          source={{ uri: record.imageUri }}
          style={styles.image}
          accessibilityLabel="The leaf that was analysed"
        />

        <View style={styles.verdict}>
          <View style={styles.verdictHead}>
            <Text style={[styles.name, { color: accent }]}>{disease.name}</Text>
            <Text style={styles.confidence}>{Math.round(record.confidence * 100)}%</Text>
          </View>
          <UrgencyBadge urgency={disease.urgency} />
        </View>

        {record.demo ? (
          <Text style={styles.demo}>
            Demo mode — placeholder output, not a diagnosis.
          </Text>
        ) : null}

        {uncertain ? (
          <Card style={styles.warnCard} accent={colors.warning}>
            <Text style={styles.warnTitle}>Low confidence</Text>
            <Text style={styles.warnBody}>
              The model is unsure. Photograph the leaf again in even daylight, filling
              the frame with a single leaf, before acting on this result.
            </Text>
          </Card>
        ) : null}

        <Text style={styles.summary}>{disease.summary}</Text>

        <Card title="All classes">
          {distribution.map((entry) => (
            <ClassBar
              key={entry.code}
              label={DISEASES[entry.code].name}
              value={entry.probability}
              emphasis={entry.code === record.code}
            />
          ))}
        </Card>

        <Card title={disease.healthy ? "Keep it that way" : "Do this now"}>
          {disease.actions.map((action) => (
            <BulletRow key={action} text={action} tint={accent} />
          ))}
        </Card>

        <Card title="What to look for">
          {disease.symptoms.map((symptom) => (
            <BulletRow key={symptom} text={symptom} tint={colors.borderStrong} />
          ))}
        </Card>

        <ActionButton
          label="Share this result"
          icon="share-outline"
          variant="secondary"
          onPress={() => void handleShare()}
        />

        <Text style={styles.latency}>
          Analysed in {record.latencyMs} ms
          {record.latencyMs > TARGET_LATENCY_MS ? ` · above the ${TARGET_LATENCY_MS} ms target` : ""}
        </Text>
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.background },
  content: { padding: spacing.lg, paddingBottom: spacing.xxl, gap: spacing.lg },
  image: {
    width: "100%",
    aspectRatio: 16 / 10,
    borderRadius: radius.lg,
    backgroundColor: colors.track,
  },
  verdict: { gap: spacing.sm },
  verdictHead: {
    flexDirection: "row",
    alignItems: "baseline",
    justifyContent: "space-between",
    gap: spacing.md,
  },
  name: { ...typography.display, flexShrink: 1 },
  confidence: { ...typography.title, color: colors.textMuted },
  demo: { ...typography.caption, color: colors.warning, marginTop: -spacing.sm },
  summary: { ...typography.body, color: colors.textMuted },
  warnCard: { paddingVertical: spacing.md },
  warnTitle: { ...typography.subheading, color: colors.warning },
  warnBody: { ...typography.caption, color: colors.text, marginTop: spacing.xs },
  latency: { ...typography.caption, color: colors.textMuted, textAlign: "center" },
});
