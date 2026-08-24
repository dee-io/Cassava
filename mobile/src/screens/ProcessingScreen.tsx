/** Figure 3.6 (b) - processing screen shown while the model runs. */

import type { NativeStackScreenProps } from "@react-navigation/native-stack";
import React, { useEffect, useRef, useState } from "react";
import { Image, StyleSheet, Text, View } from "react-native";

import { AppHeader } from "@/components/AppHeader";
import { ConfidenceBar } from "@/components/ConfidenceBar";
import { PrimaryButton } from "@/components/PrimaryButton";
import type { RootStackParamList } from "@/navigation";
import { getClassifier } from "@/services/classifier";
import { addScan } from "@/services/history";
import { colors, radius, spacing, typography } from "@/theme";

type Props = NativeStackScreenProps<RootStackParamList, "Processing">;

const STAGES = [
  "Preparing leaf image…",
  "Extracting leaf features",
  "Running hybrid CNN model",
  "Scoring disease classes",
] as const;

export function ProcessingScreen({ navigation, route }: Props): React.JSX.Element {
  const { imageUri } = route.params;
  const [stage, setStage] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const cancelled = useRef(false);

  useEffect(() => {
    cancelled.current = false;

    // The stage text is a progress indication, not a measurement: inference is
    // a single opaque call, so the UI advances on a timer and stops at the last
    // stage until the real result arrives.
    const ticker = setInterval(() => {
      setStage((current) => Math.min(current + 1, STAGES.length - 1));
    }, 450);

    void (async () => {
      try {
        const { prediction, previewUri } = await getClassifier().classify(imageUri);
        const record = await addScan(prediction, previewUri);
        if (!cancelled.current) {
          navigation.replace("Result", { record });
        }
      } catch (caught) {
        if (!cancelled.current) {
          setError(caught instanceof Error ? caught.message : String(caught));
        }
      } finally {
        clearInterval(ticker);
      }
    })();

    return () => {
      cancelled.current = true;
      clearInterval(ticker);
    };
  }, [imageUri, navigation]);

  const progress = (stage + 1) / STAGES.length;

  return (
    <View style={styles.container}>
      <AppHeader />
      <View style={styles.content}>
        {error ? (
          <>
            <Text style={styles.errorTitle}>Analysis failed</Text>
            <Text style={styles.errorBody}>{error}</Text>
            <PrimaryButton label="Back to home" onPress={() => navigation.popToTop()} />
          </>
        ) : (
          <>
            <Text style={styles.caption}>Analysing leaf image…</Text>
            <Image
              source={{ uri: imageUri }}
              style={styles.preview}
              resizeMode="cover"
              accessibilityLabel="Cassava leaf being analysed"
            />
            <View style={styles.barWrapper}>
              <ConfidenceBar value={progress} color={colors.primary} height={12} />
            </View>
            <Text style={styles.progressText}>
              Processing… {Math.round(progress * 100)}%
            </Text>
            <Text style={styles.stage}>{STAGES[stage]}</Text>
            <Text style={styles.model}>MobileNetV2 + EfficientNetB0</Text>
          </>
        )}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.background },
  content: { flex: 1, alignItems: "center", padding: spacing.lg },
  caption: { ...typography.body, color: colors.textMuted, marginBottom: spacing.md },
  preview: {
    width: "85%",
    aspectRatio: 1,
    borderRadius: radius.md,
    borderWidth: 1,
    borderColor: colors.primary,
    backgroundColor: colors.healthySurface,
  },
  barWrapper: { width: "70%", marginTop: spacing.lg },
  progressText: {
    ...typography.subheading,
    color: colors.primary,
    marginTop: spacing.md,
  },
  stage: { ...typography.caption, color: colors.textMuted, marginTop: spacing.md },
  model: { ...typography.caption, color: colors.textMuted, marginTop: spacing.sm },
  errorTitle: { ...typography.heading, color: colors.danger, marginBottom: spacing.sm },
  errorBody: {
    ...typography.body,
    color: colors.text,
    textAlign: "center",
    marginBottom: spacing.lg,
  },
});
