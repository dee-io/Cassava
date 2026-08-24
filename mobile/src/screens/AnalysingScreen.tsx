/** Shown while the model runs. Sits above the tabs — it is about one leaf. */

import type { NativeStackScreenProps } from "@react-navigation/native-stack";
import React, { useEffect, useRef, useState } from "react";
import { Image, StyleSheet, Text, View } from "react-native";

import { ActionButton } from "@/components/ActionButton";
import { ScreenHeader } from "@/components/ScreenHeader";
import type { RootStackParamList } from "@/navigation";
import { getClassifier } from "@/services/classifier";
import { addScan } from "@/services/history";
import { colors, radius, spacing, typography } from "@/theme";

type Props = NativeStackScreenProps<RootStackParamList, "Analysing">;

const STAGES = [
  "Preparing the image",
  "Reading leaf features",
  "Running EfficientNetB3",
  "Scoring the five classes",
] as const;

export function AnalysingScreen({ navigation, route }: Props): React.JSX.Element {
  const { imageUri } = route.params;
  const [stage, setStage] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const cancelled = useRef(false);

  useEffect(() => {
    cancelled.current = false;

    // The stage text is an indication of progress, not a measurement: inference
    // is a single opaque call, so the text advances on a timer and holds at the
    // last stage until the real result arrives.
    const ticker = setInterval(() => {
      setStage((current) => Math.min(current + 1, STAGES.length - 1));
    }, 450);

    void (async () => {
      try {
        const { prediction, previewUri } = await getClassifier().classify(imageUri);
        const record = await addScan(prediction, previewUri);
        if (!cancelled.current) navigation.replace("Diagnosis", { record });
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
      <ScreenHeader title="Analysing" onBack={() => navigation.goBack()} />
      <View style={styles.content}>
        {error ? (
          <>
            <Text style={styles.errorTitle}>Analysis failed</Text>
            <Text style={styles.errorBody}>{error}</Text>
            <ActionButton label="Back to scan" onPress={() => navigation.goBack()} />
          </>
        ) : (
          <>
            <Image
              source={{ uri: imageUri }}
              style={styles.preview}
              accessibilityLabel="The leaf being analysed"
            />
            <View style={styles.track}>
              <View style={[styles.fill, { width: `${progress * 100}%` }]} />
            </View>
            <Text style={styles.stage}>{STAGES[stage]}</Text>
            <Text style={styles.hint}>This runs on the phone — no network needed.</Text>
          </>
        )}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.background },
  content: { flex: 1, alignItems: "center", padding: spacing.xl, gap: spacing.lg },
  preview: {
    width: "100%",
    aspectRatio: 1,
    borderRadius: radius.lg,
    backgroundColor: colors.track,
  },
  track: {
    width: "100%",
    height: 8,
    borderRadius: radius.pill,
    backgroundColor: colors.track,
    overflow: "hidden",
  },
  fill: { height: "100%", borderRadius: radius.pill, backgroundColor: colors.primary },
  stage: { ...typography.subheading, color: colors.text },
  hint: { ...typography.caption, color: colors.textMuted, textAlign: "center" },
  errorTitle: { ...typography.title, color: colors.danger },
  errorBody: { ...typography.body, color: colors.text, textAlign: "center" },
});
