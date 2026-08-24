import { StrictMode } from "react";
import { createRoot } from "react-dom/client";

import { App } from "./App";
import { registerServiceWorker } from "./serviceWorker";
import "./styles/global.css";

const container = document.getElementById("root");
if (!container) throw new Error("The page has no #root element to mount into.");

createRoot(container).render(
  <StrictMode>
    <App />
  </StrictMode>,
);

// Cache the shell (and, on first scan, the weights) so the app opens and
// diagnoses with the network off — the field it is built for has no signal.
registerServiceWorker();
