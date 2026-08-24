/** Figure 3.6 (a) - home / capture screen. */

import type { NativeStackScreenProps } from "@react-navigation/native-stack";
import { useFocusEffect } from "@react-navigation/native";
import React, { useCallback, useState } from "react";
import { Alert, ScrollView, StyleSheet, Text, View } from "react-native";

import { AppHeader } from "@/components/AppHeader";
import { DemoBanner } from "@/components/DemoBanner";
import { PrimaryButton } from "@/components/PrimaryButton";
import { ScanHistoryItem } from "@/components/ScanHistoryItem";
import type { RootStackParamList } from "@/navigation";
import { getClassifier } from "@/services/classifier";
import { loadHistory } from "@/services/history";
import { PermissionDeniedError, pickImage, type ImageSource } from "@/services/imageSource";
import type { ScanRecord } from "@/services/types";
import { colors, radius, spacing, typography } from "@/theme";

type Props = NativeStackScreenProps<RootStackParamList, "Home">;

export function HomeScreen({ navigation }: Props): React.JSX.Element {
  const [history, setHistory] = useState<ScanRecord[]>([]);
  const [demoMode, setDemoMode] = useState(false);
  const [picking, setPicking] = useState<ImageSource | null>(null);

  // Refresh on focus so a scan completed on the result screen appears here.
  useFocusEffect(
    useCallback(() => {
      let active = true;
      void loadHistory().then((records) => {
        if (active) setHistory(records);
      });
      // Warming the interpreter here keeps the first real scan fast.
      void getClassifier()
        .load()
        .then(() => {
          if (active) setDemoMode(getClassifier().reason !== null);
        });
      return () => {
        active = false;
      };
    }, []),
  );

  const handlePick = useCallback(
    async (source: ImageSource) => {
      setPicking(source);
      try {
        const uri = await pickImage(source);
        if (uri) {
          navigation.navigate("Processing", { imageUri: uri });
        }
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
      <AppHeader />
      <ScrollView contentContainerStyle={styles.content}>
        {demoMode ? <DemoBanner /> : null}

        <View style={styles.hero}>
          <View style={styles.logo}>
            <Text style={styles.logoGlyph}>🌿</Text>
          </View>
          <Text style={styles.appName}>CassavaGuard</Text>
          <Text style={styles.tagline}>AI Disease Detector</Text>
        </View>

        <PrimaryButton
          label="Take a Photo"
          icon="📷"
          variant="primary"
          busy={picking === "camera"}
          disabled={picking !== null}
          onPress={() => void handlePick("camera")}
        />
        <PrimaryButton
          label="Upload from Gallery"
          icon="🖼"
          variant="secondary"
          busy={picking === "gallery"}
          disabled={picking !== null}
          onPress={() => void handlePick("gallery")}
        />

        <View style={styles.divider} />
        <Text style={styles.sectionTitle}>Recent scans</Text>

        {history.length === 0 ? (
          <Text style={styles.empty}>
            No scans yet. Photograph a cassava leaf to get started.
          </Text>
        ) : (
          history.map((record) => (
            <ScanHistoryItem
              key={record.id}
              record={record}
              onPress={(selected) => navigation.navigate("Result", { record: selected })}
            />
          ))
        )}
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.background },
  content: { padding: spacing.lg, paddingBottom: spacing.xl },
  hero: { alignItems: "center", marginBottom: spacing.lg },
  logo: {
    width: 64,
    height: 64,
    borderRadius: radius.md,
    backgroundColor: colors.primary,
    alignItems: "center",
    justifyContent: "center",
  },
  logoGlyph: { fontSize: 30 },
  appName: { ...typography.title, color: colors.primaryDark, marginTop: spacing.sm },
  tagline: { ...typography.caption, color: colors.textMuted },
  divider: {
    height: 1,
    backgroundColor: colors.border,
    marginVertical: spacing.lg,
  },
  sectionTitle: {
    ...typography.caption,
    color: colors.textMuted,
    textAlign: "center",
    marginBottom: spacing.md,
  },
  empty: {
    ...typography.caption,
    color: colors.textMuted,
    textAlign: "center",
    paddingVertical: spacing.md,
  },
});
