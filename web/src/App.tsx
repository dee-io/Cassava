import { useCallback, useEffect, useState, type JSX } from "react";

import { ScreenHeader } from "./components/ScreenHeader";
import { TabBar } from "./components/TabBar";
import {
  activeTab,
  parseRoute,
  routeHash,
  TAB_TITLE,
  type Route,
  type Tab,
} from "./navigation";
import { AnalysingScreen } from "./screens/AnalysingScreen";
import { DiagnosisScreen } from "./screens/DiagnosisScreen";
import { GuideScreen } from "./screens/GuideScreen";
import { HistoryScreen } from "./screens/HistoryScreen";
import { ScanScreen } from "./screens/ScanScreen";
import { findScan } from "./services/history";
import type { ScanRecord } from "./services/types";

function currentRoute(): Route {
  return parseRoute(window.location.hash);
}

export function App(): JSX.Element {
  const [route, setRoute] = useState<Route>(currentRoute);
  const [pending, setPending] = useState<Blob | null>(null);
  const [record, setRecord] = useState<ScanRecord | null>(null);

  useEffect(() => {
    const onHashChange = () => setRoute(currentRoute());
    window.addEventListener("hashchange", onHashChange);
    return () => window.removeEventListener("hashchange", onHashChange);
  }, []);

  const go = useCallback((next: Route, replace = false) => {
    const hash = routeHash(next);
    if (replace) window.history.replaceState(null, "", hash);
    else window.location.hash = hash;
    setRoute(next);
  }, []);

  // A diagnosis is addressed by scan id, so a reload — or a link the farmer
  // shares with themselves — reopens the same result from the device's history.
  useEffect(() => {
    if (route.name !== "diagnosis") return;
    if (record?.id === route.id) return;

    let active = true;
    void findScan(route.id).then((found) => {
      if (!active) return;
      if (found) setRecord(found);
      else go({ name: "history" }, true);
    });
    return () => {
      active = false;
    };
  }, [route, record, go]);

  // Nothing to analyse after a reload on #/analysing: the image lived in memory.
  useEffect(() => {
    if (route.name === "analysing" && !pending) go({ name: "scan" }, true);
  }, [route, pending, go]);

  const startScan = useCallback(
    (image: Blob) => {
      setPending(image);
      go({ name: "analysing" });
    },
    [go],
  );

  const finishScan = useCallback(
    (scanned: ScanRecord) => {
      setPending(null);
      setRecord(scanned);
      // Replace, so the phone's back button leaves the finished scan for the
      // scan tab rather than re-running the analysis.
      go({ name: "diagnosis", id: scanned.id }, true);
    },
    [go],
  );

  const selectTab = useCallback(
    (tab: Tab) => {
      setPending(null);
      go({ name: tab });
    },
    [go],
  );

  const title =
    route.name === "analysing"
      ? "Analysing"
      : route.name === "diagnosis"
        ? "Diagnosis"
        : TAB_TITLE[route.name];

  const back =
    route.name === "analysing" || route.name === "diagnosis"
      ? () => {
          setPending(null);
          go({ name: activeTab(route) }, true);
        }
      : undefined;

  return (
    <div className="app">
      <ScreenHeader title={title} onBack={back} />

      <main className="screen">
        {route.name === "scan" ? <ScanScreen onImage={startScan} /> : null}

        {route.name === "history" ? (
          <HistoryScreen
            onOpen={(selected) => {
              setRecord(selected);
              go({ name: "diagnosis", id: selected.id });
            }}
          />
        ) : null}

        {route.name === "guide" ? <GuideScreen /> : null}

        {route.name === "analysing" && pending ? (
          <AnalysingScreen
            image={pending}
            onDone={finishScan}
            onCancel={() => {
              setPending(null);
              go({ name: "scan" }, true);
            }}
          />
        ) : null}

        {route.name === "diagnosis" && record?.id === route.id ? (
          <DiagnosisScreen
            record={record}
            onScanAnother={() => {
              setPending(null);
              go({ name: "scan" });
            }}
          />
        ) : null}
      </main>

      <TabBar active={activeTab(route)} onSelect={selectTab} />
    </div>
  );
}
