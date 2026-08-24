import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";
import { VitePWA } from "vite-plugin-pwa";

export default defineConfig({
  // Relative asset URLs, so a build also works from a subdirectory such as
  // GitHub Pages without being rebuilt for that host.
  base: "./",
  plugins: [
    react(),
    VitePWA({
      registerType: "autoUpdate",
      includeAssets: ["icon.svg", "icon-180.png", "model/labels.json"],
      manifest: {
        name: "CassavaGuard — cassava leaf diagnosis",
        short_name: "CassavaGuard",
        description:
          "Photograph a cassava leaf and get a disease diagnosis on your device. The model runs in the browser; nothing is uploaded.",
        theme_color: "#0F3D2E",
        background_color: "#F7F9F7",
        display: "standalone",
        orientation: "portrait",
        start_url: "./",
        scope: "./",
        categories: ["agriculture", "utilities", "productivity"],
        icons: [
          { src: "icon-192.png", sizes: "192x192", type: "image/png" },
          { src: "icon-512.png", sizes: "512x512", type: "image/png" },
          { src: "icon-512.png", sizes: "512x512", type: "image/png", purpose: "maskable" },
        ],
      },
      workbox: {
        // The TensorFlow.js runtime chunk is comfortably over the 2 MiB default.
        maximumFileSizeToCacheInBytes: 12 * 1024 * 1024,
        globPatterns: ["**/*.{js,css,html,svg,png,json}"],
        // The weights are tens of megabytes and the TensorFlow.js runtime is
        // two more: too much to precache on a first visit, and pointless on a
        // deployment with no model at all. Both are immutable once built, so
        // the first scan puts them in the cache and every later scan works
        // with the network off.
        globIgnores: ["**/model/*.bin", "**/model/model.json", "**/assets/tfjs-*.js"],
        runtimeCaching: [
          {
            urlPattern: ({ url }) =>
              url.pathname.includes("/model/") || /\/tfjs-[\w-]+\.js$/.test(url.pathname),
            handler: "CacheFirst",
            options: {
              cacheName: "cassavaguard-model-v1",
              expiration: { maxEntries: 64 },
              cacheableResponse: { statuses: [0, 200] },
            },
          },
        ],
      },
      devOptions: { enabled: false },
    }),
  ],
  build: {
    rollupOptions: {
      output: {
        manualChunks: {
          // Keep the runtime out of the app chunk so a demo-mode visit, and
          // every app update, does not re-download it.
          tfjs: ["@tensorflow/tfjs"],
        },
      },
    },
  },
  test: {
    environment: "node",
    include: ["tests/**/*.test.ts"],
  },
});
