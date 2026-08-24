import type { ScanRecord } from "@/services/types";

/** Screen graph: Home -> Processing -> Result -> Treatment. */
export type RootStackParamList = {
  Home: undefined;
  Processing: { imageUri: string };
  Result: { record: ScanRecord };
  Treatment: { record: ScanRecord };
};
