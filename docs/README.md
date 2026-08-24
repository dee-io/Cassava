# Figures and preview

## Interactive app preview

`app-preview.html` is a self-contained, interactive preview of the CassavaGuard
interface — the three tabs and the two per-leaf screens, with the real
navigation flow. Open it in any browser, or view the published copy:

**https://claude.ai/code/artifact/64e3bca9-7934-4c95-9205-d3062a5ac7d3**

It is a faithful HTML render of the screens, not the compiled Android app. The
palette is copied from `mobile/src/theme.ts` and the disease symptoms and
treatment steps are parsed out of `mobile/src/constants/diseases.ts`, so the
content cannot drift from the app it depicts. Confidence scores shown in it are
illustrative, not model output — the same distinction the app itself draws while
running in demo mode.

To see the real app, build it: `cd mobile && npx expo prebuild && npm run android`.

## Architecture figures

Regenerated for the modified EfficientNetB3 design. These are copies of the
figures embedded in the dissertation; `dissertation/make_figures.py` produces
both.

| File | Figure |
|---|---|
| `fig3.1-system-architecture.png` | Figure 3.1 — end-to-end system architecture |
| `fig3.2-model-architecture.png` | Figure 3.2 — layer-by-layer model |
| `fig3.5-two-phase-training.png` | Figure 3.5 — two-phase transfer learning |
| `fig3.6-mobile-interface.png` | Figure 3.6 — the original interface concept |
