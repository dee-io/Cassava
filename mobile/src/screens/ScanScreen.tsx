/** Tab 1 — capture a leaf. */

import type { NativeStackNavigationProp } from "@react-navigation/native-stack";
import { useNavigation } from "@react-navigation/native";
import React, { useCallback, useState } from "react";
import { Alert, ScrollView, StyleSheet, Text, View } from "react-native";

import { ActionButton } from "@/components/ActionButton";
import { Card } from "@/components/Card";
import { ScreenHeader } from "@/components/ScreenHeader";
import { TipRow } from "@/components/TipRow";
import { CAPTURE_TIPS } from "@/constants/diseases";
import type { RootStackParamList } from "@/navigation";
import { getClassifier } from "@/services/classifier";
import { PermissionDeniedError, pickImage, type ImageSource } from "@/services/imageSource";
import { colors, spacing, typography } from "@/theme";

export function ScanScreen(): React.JSX.Element {
  const navigation = useNavigation<NativeStackNavigationProp<RootStackParamList>>();
  const [picking, setPicking] = useState<ImageSource | null>(null);
  const [demo, setDemo] = useState(false);

  React.useEffect(() => {
    // Warm the interpreter so the first real scan is not the slow one.
    let active = true;
    void getClassifier()
      .load()
      .then(() => {
        if (active) setDemo(getClassifier().reason !== null);
      });
    return () => {
      active = false;
    };
  }, []);

  const handlePick = useCallback(
    async (source: ImageSource) => {
      setPicking(source);
      try {
        const uri = await pickImage(source);
        if (uri) navigation.navigate("Analysing", { imageUri: uri });
      } catch (error) {
        Alert.alert(
          error instanceof PermissionDeniedError ? "Permission needed" : "Could not open image",
          error instanceof Error ? error.message : String(error),
        );
      } finally {
        setPicking(null);
      }
    },
    [navigation],
  );

  return (
    <View style={styles.container}>
      <ScreenHeader title="Scan" />
      <ScrollView contentContainerStyle={styles.content}>
        <Text style={styles.title}>Diagnose a cassava leaf</Text>
        <Text style={styles.subtitle}>
          Analysis runs entirely on this phone. No network needed.
        </Text>

        {demo ? (
          <Card style={styles.demoCard} accent={colors.warning}>
            <Text style={styles.demoTitle}>Demo mode — no trained model</Text>
            <Text style={styles.demoBody}>
              Results are placeholders, not diagnoses, until a trained model is bundled.
            </Text>
          </Card>
        ) : null}

        <View style={styles.actions}>
          <ActionButton
            label="Photograph a leaf"
            icon="camera-outline"
            busy={picking === "camera"}
            disabled={picking !== null}
            onPress={() => void handlePick("camera")}
          />
          <ActionButton
            label="Choose an existing photo"
            icon="image-outline"
            variant="secondary"
            busy={picking === "gallery"}
            disabled={picking !== null}
            onPress={() => void handlePick("gallery")}
          />
        </View>

        <Card title="For an accurate reading">
          {CAPTURE_TIPS.map((tip) => (
            <TipRow key={tip} text={tip} />
          ))}
        </Card>
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.background },
  content: { padding: spacing.lg, paddingBottom: spacing.xxl, gap: spacing.lg },
  title: { ...typography.display, color: colors.text },
  subtitle: { ...typography.body, color: colors.textMuted, marginTop: -spacing.sm },
  actions: { gap: spacing.md },
  demoCard: { paddingVertical: spacing.md },
  demoTitle: { ...typography.subheading, color: colors.warning },
  demoBody: { ...typography.caption, color: colors.textMuted, marginTop: spacing.xs },
});
