/**
 * Treatment guide reached from the result screen.
 *
 * Detection on its own does not save a crop - Section 1.4 frames the system as
 * a decision-support tool, so the app has to tell the farmer what to do next.
 */

import type { NativeStackScreenProps } from "@react-navigation/native-stack";
import React from "react";
import { ScrollView, StyleSheet, Text, View } from "react-native";

import { AppHeader } from "@/components/AppHeader";
import { PrimaryButton } from "@/components/PrimaryButton";
import { getDisease } from "@/constants/diseases";
import type { RootStackParamList } from "@/navigation";
import { colors, radius, spacing, typography } from "@/theme";

type Props = NativeStackScreenProps<RootStackParamList, "Treatment">;

export function TreatmentScreen({ navigation, route }: Props): React.JSX.Element {
  const disease = getDisease(route.params.record.code);

  return (
    <View style={styles.container}>
      <AppHeader subtitle="Treatment guide" />
      <ScrollView contentContainerStyle={styles.content}>
        <Text style={styles.title}>{disease.label}</Text>
        <Text style={styles.cause}>{disease.cause}</Text>

        <Text style={styles.sectionTitle}>
          {disease.healthy ? "Keep the crop healthy" : "Recommended action"}
        </Text>
        {disease.treatment.map((step, index) => (
          <View key={step} style={styles.step}>
            <Text style={styles.stepNumber}>{index + 1}</Text>
            <Text style={styles.stepText}>{step}</Text>
          </View>
        ))}

        <Text style={styles.disclaimer}>
          CassavaGuard supports your own judgement; it does not replace it. For a
          widespread or severe outbreak, contact your local agricultural extension
          officer before applying any chemical treatment.
        </Text>

        <PrimaryButton label="Back to result" onPress={() => navigation.goBack()} />
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.background },
  content: { padding: spacing.lg, paddingBottom: spacing.xl },
  title: { ...typography.heading, color: colors.primaryDark },
  cause: { ...typography.body, color: colors.textMuted, marginTop: spacing.xs },
  sectionTitle: {
    ...typography.subheading,
    color: colors.text,
    marginTop: spacing.lg,
    marginBottom: spacing.md,
  },
  step: { flexDirection: "row", marginBottom: spacing.md },
  stepNumber: {
    ...typography.caption,
    fontWeight: "700",
    color: colors.textInverse,
    backgroundColor: colors.primary,
    width: 24,
    height: 24,
    borderRadius: 12,
    textAlign: "center",
    lineHeight: 24,
    marginRight: spacing.md,
    overflow: "hidden",
  },
  stepText: { ...typography.body, color: colors.text, flex: 1 },
  disclaimer: {
    ...typography.caption,
    color: colors.textMuted,
    backgroundColor: colors.surface,
    borderRadius: radius.sm,
    borderWidth: 1,
    borderColor: colors.border,
    padding: spacing.md,
    marginVertical: spacing.lg,
  },
});
