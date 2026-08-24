/** Tab 3 — the five conditions, read before scouting rather than after. */

import React from "react";
import { ScrollView, StyleSheet, Text, View } from "react-native";

import { BulletRow } from "@/components/BulletRow";
import { Card } from "@/components/Card";
import { ScreenHeader } from "@/components/ScreenHeader";
import { UrgencyBadge, urgencyColor } from "@/components/UrgencyBadge";
import { DISEASES, DISEASE_ORDER } from "@/constants/diseases";
import { colors, spacing, typography } from "@/theme";

export function GuideScreen(): React.JSX.Element {
  return (
    <View style={styles.container}>
      <ScreenHeader title="Guide" />
      <ScrollView contentContainerStyle={styles.content}>
        <Text style={styles.intro}>
          The five conditions this app can recognise. Read them before scouting so you
          know what the model is looking for.
        </Text>

        {DISEASE_ORDER.map((code) => {
          const disease = DISEASES[code];
          const accent = disease.healthy
            ? colors.healthy
            : urgencyColor(disease.urgency);

          return (
            <Card key={code} accent={accent} style={styles.card}>
              <Text style={styles.name}>{disease.fullName}</Text>
              <View style={styles.badgeRow}>
                <UrgencyBadge urgency={disease.urgency} />
              </View>
              <Text style={styles.summary}>{disease.summary}</Text>

              <Text style={styles.subhead}>On the leaf</Text>
              {disease.symptoms.map((symptom) => (
                <BulletRow key={symptom} text={symptom} tint={accent} />
              ))}
            </Card>
          );
        })}

        <Text style={styles.footer}>
          CassavaGuard supports your judgement; it does not replace it. For a widespread
          or severe outbreak, contact your local agricultural extension officer before
          applying any chemical treatment.
        </Text>
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.background },
  content: { padding: spacing.lg, paddingBottom: spacing.xxl, gap: spacing.md },
  intro: { ...typography.body, color: colors.textMuted, marginBottom: spacing.xs },
  card: { gap: spacing.sm },
  name: { ...typography.heading, color: colors.text },
  badgeRow: { flexDirection: "row" },
  summary: { ...typography.caption, color: colors.textMuted },
  subhead: {
    ...typography.overline,
    color: colors.textMuted,
    marginTop: spacing.sm,
    marginBottom: spacing.sm,
  },
  footer: {
    ...typography.caption,
    color: colors.textMuted,
    marginTop: spacing.sm,
  },
});
