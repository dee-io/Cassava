import type { NavigatorScreenParams } from "@react-navigation/native";

import type { ScanRecord } from "@/services/types";

/** The three tabs along the bottom. */
export type TabParamList = {
  Scan: undefined;
  History: undefined;
  Guide: undefined;
};

/**
 * Analysing and Diagnosis sit above the tabs: both are about one leaf, and
 * neither should be reachable from the tab bar.
 */
export type RootStackParamList = {
  Tabs: NavigatorScreenParams<TabParamList>;
  Analysing: { imageUri: string };
  Diagnosis: { record: ScanRecord };
};
