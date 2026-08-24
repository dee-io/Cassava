/** Shown while the model runs. It is about one leaf, so it sits above the tabs. */

import { useEffect, useRef, useState, type JSX } from "react";

import { ActionButton } from "../components/ActionButton";
import { getClassifier } from "../services/classifier";
import { addScan } from "../services/history";
import type { ScanRecord } from "../services/types";

const STAGES = [
  "Preparing the image",
  "Reading leaf features",
  "Running EfficientNetB3",
  "Scoring the five classes",
] as const;

export function AnalysingScreen({
  image,
  onDone,
  onCancel,
}: {
  image: Blob;
  onDone: (record: ScanRecord) => void;
  onCancel: () => void;
}): JSX.Element {
  const [stage, setStage] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const cancelled = useRef(false);

  useEffect(() => {
    const url = URL.createObjectURL(image);
    setPreview(url);
    return () => URL.revokeObjectURL(url);
  }, [image]);

  useEffect(() => {
    cancelled.current = false;

    // The stage text indicates progress, it does not measure it: inference is a
    // single opaque call, so the text advances on a timer and holds at the last
    // stage until the real result arrives.
    const ticker = window.setInterval(() => {
      setStage((current) => Math.min(current + 1, STAGES.length - 1));
    }, 450);

    void (async () => {
      try {
        const { prediction, previewUri } = await getClassifier().classify(image);
        const record = await addScan(prediction, previewUri);
        if (!cancelled.current) onDone(record);
      } catch (caught) {
        if (!cancelled.current) {
          setError(caught instanceof Error ? caught.message : String(caught));
        }
      } finally {
        window.clearInterval(ticker);
      }
    })();

    return () => {
      cancelled.current = true;
      window.clearInterval(ticker);
    };
  }, [image, onDone]);

  if (error) {
    return (
      <div className="stack">
        <h2 className="title" style={{ color: "var(--cg-danger)" }}>
          Analysis failed
        </h2>
        <p className="body">{error}</p>
        <ActionButton label="Back to scan" onClick={onCancel} />
      </div>
    );
  }

  const progress = ((stage + 1) / STAGES.length) * 100;

  return (
    <div className="analysing">
      {preview ? (
        <img className="analysing__preview" src={preview} alt="The leaf being analysed" />
      ) : (
        <div className="analysing__preview" />
      )}
      <div className="progress">
        <div className="progress__fill" style={{ width: `${progress}%` }} />
      </div>
      <p className="subheading" role="status">
        {STAGES[stage]}
      </p>
      <p className="caption muted center">This runs on the phone — no network needed.</p>
    </div>
  );
}
