/** The verdict for one leaf. */

import { useMemo, useState, type JSX } from "react";

import { ActionButton } from "../components/ActionButton";
import { Banner } from "../components/Banner";
import { Card } from "../components/Card";
import { ClassBar } from "../components/ClassBar";
import { Icon, type IconName } from "../components/Icon";
import { BulletRow } from "../components/Rows";
import { UrgencyBadge, urgencyColor } from "../components/UrgencyBadge";
import { LOW_CONFIDENCE_THRESHOLD, TARGET_LATENCY_MS } from "../config";
import { DISEASES, getDisease } from "../constants/diseases";
import { formatReport } from "../services/report";
import type { QualityCode } from "../services/quality";
import { ranked } from "../services/softmax";
import type { ScanRecord } from "../services/types";
import { colors } from "../theme";

const HINT_ICON: Record<QualityCode, IconName> = {
  focus: "camera",
  dark: "camera",
  bright: "camera",
  coverage: "alert",
};

const percent = (value: number) => Math.round(value * 100);

export function DiagnosisScreen({
  record,
  onScanAnother,
}: {
  record: ScanRecord;
  onScanAnother: () => void;
}): JSX.Element {
  const [shared, setShared] = useState<"idle" | "copied" | "failed">("idle");
  const disease = getDisease(record.code);
  const accent = disease.healthy ? colors.healthy : urgencyColor(disease.urgency);
  const uncertain = record.confidence < LOW_CONFIDENCE_THRESHOLD;
  const distribution = useMemo(() => ranked(record.probabilities), [record.probabilities]);

  const share = async () => {
    const text = formatReport(record);
    try {
      if (navigator.share) {
        await navigator.share({ title: "CassavaGuard — Leaf Diagnosis", text });
        return;
      }
      await navigator.clipboard.writeText(text);
      setShared("copied");
      window.setTimeout(() => setShared("idle"), 2500);
    } catch (error) {
      // A cancelled share sheet is not a failure worth shouting about.
      if (error instanceof DOMException && error.name === "AbortError") return;
      setShared("failed");
    }
  };

  return (
    <div className="stack">
      {uncertain ? (
        <Banner tone="warn">
          <strong>Uncertain result</strong> — the best match is only{" "}
          {percent(record.confidence)}%, below the {percent(LOW_CONFIDENCE_THRESHOLD)}%
          threshold. Treat this as a hint and retake the photo before acting on it.
        </Banner>
      ) : null}

      {record.demo ? (
        <Banner tone="warn">
          <strong>Demo mode</strong> — placeholder output, not a diagnosis.
        </Banner>
      ) : null}

      {record.hints.map((hint) => (
        <Banner key={hint.code} tone={hint.tone} icon={HINT_ICON[hint.code]}>
          {hint.message}
        </Banner>
      ))}

      <Card>
        <div className="stack stack--tight">
          <UrgencyBadge urgency={disease.urgency} />
          <h2 className="verdict__name" style={{ color: accent }}>
            {disease.fullName}
          </h2>
          <p className="verdict__meta">
            {percent(record.confidence)}% confidence · {record.code}
          </p>
          <p className="caption muted" style={{ marginTop: 6 }}>
            {disease.summary}
          </p>
        </div>
      </Card>

      <Card title="All classes">
        <div className="card__list">
          {distribution.map((entry) => (
            <ClassBar
              key={entry.code}
              label={DISEASES[entry.code].name}
              value={entry.probability}
              accent={accent}
              lead={entry.code === record.code}
            />
          ))}
        </div>
      </Card>

      <div className="stack diagnosis-grid">
        <div className="stack">
          <figure className="stack stack--tight" style={{ margin: 0 }}>
            <img className="leaf-image" src={record.imageUri} alt="The leaf that was analysed" />
            <figcaption className="caption muted center">
              The 300 × 300 crop the model was given
            </figcaption>
          </figure>

          <Card title={disease.healthy ? "Keep it that way" : "Do this now"} accent={accent}>
            <ul className="card__list">
              {disease.actions.map((action) => (
                <BulletRow key={action} text={action} tint={accent} />
              ))}
            </ul>
          </Card>
        </div>

        <div className="stack">
          <Card title="What to look for">
            <ul className="card__list">
              {disease.symptoms.map((symptom) => (
                <BulletRow key={symptom} text={symptom} />
              ))}
            </ul>
          </Card>

          <div className="actions">
            <ActionButton
              label={shared === "copied" ? "Report copied" : "Share this result"}
              icon="share"
              variant="secondary"
              onClick={() => void share()}
            />
            <ActionButton label="Scan another leaf" icon="scan" onClick={onScanAnother} />
          </div>

          {shared === "failed" ? (
            <p className="caption center" style={{ color: colors.danger }}>
              This browser would not share or copy the report.
            </p>
          ) : null}

          <p className="caption muted center">
            <Icon name="offline" size={13} /> Analysed on this device in{" "}
            {record.latencyMs < 1 ? "under 1 ms" : `${record.latencyMs} ms`}
            {record.latencyMs > TARGET_LATENCY_MS
              ? ` · above the ${TARGET_LATENCY_MS} ms target`
              : ""}
          </p>
        </div>
      </div>
    </div>
  );
}
