/** Camera and gallery access for the two capture buttons on the home screen. */

import * as ImagePicker from "expo-image-picker";

export type ImageSource = "camera" | "gallery";

export class PermissionDeniedError extends Error {
  constructor(source: ImageSource) {
    super(
      source === "camera"
        ? "CassavaGuard needs camera access to photograph a leaf. Enable it in Settings."
        : "CassavaGuard needs photo access to read a leaf image. Enable it in Settings.",
    );
    this.name = "PermissionDeniedError";
  }
}

const PICKER_OPTIONS: ImagePicker.ImagePickerOptions = {
  mediaTypes: ImagePicker.MediaTypeOptions.Images,
  allowsEditing: true,
  // A square crop matches the model's 224 x 224 input, so the farmer chooses
  // what gets analysed instead of the resize silently distorting the leaf.
  aspect: [1, 1],
  quality: 1,
};

/** Returns the picked image URI, or null if the user cancelled. */
export async function pickImage(source: ImageSource): Promise<string | null> {
  const permission =
    source === "camera"
      ? await ImagePicker.requestCameraPermissionsAsync()
      : await ImagePicker.requestMediaLibraryPermissionsAsync();

  if (!permission.granted) {
    throw new PermissionDeniedError(source);
  }

  const result =
    source === "camera"
      ? await ImagePicker.launchCameraAsync(PICKER_OPTIONS)
      : await ImagePicker.launchImageLibraryAsync(PICKER_OPTIONS);

  if (result.canceled || result.assets.length === 0) {
    return null;
  }
  return result.assets[0]!.uri;
}
