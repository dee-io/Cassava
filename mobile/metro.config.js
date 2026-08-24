const { getDefaultConfig } = require("expo/metro-config");

const config = getDefaultConfig(__dirname);

// Metro treats unknown extensions as source files; .tflite must be bundled as
// a binary asset so `require()` returns an asset handle the native TFLite
// module can open.
config.resolver.assetExts.push("tflite");

module.exports = config;
