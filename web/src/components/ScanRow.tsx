import type { JSX } from "react";

import { LOW_CONFIDENCE_THRESHOLD } from "../config";
import { getDisease } from "../constants/diseases";
import type { ScanRecord } from "../services/types";
import { Icon } from "./Icon";
import { urgencyColor } from "./UrgencyBadge";

/** "23 Aug 14:12" — day and time are what distinguish one scan of a plant
 *  from last week's scan of the same plant. */
const WHEN = new Intl.DateTimeFormat(undefined, {
  day: "numeric",
  month: "short",
  hour: "2-digit",
  minute: "2-digit",
  hour12: false,
});

export function ScanRow({
  record,
  onOpen,
}: {
  record: ScanRecord;
  onOpen: (record: ScanRecord) => void;
}): JSX.Element {
  const disease = getDisease(record.code);
  const tint = disease.healthy ? "#1E7A4D" : urgencyColor(disease.urgency);
  const uncertain = record.confidence < LOW_CONFIDENCE_THRESHOLD;

  return (
    <button type="button" className="scanrow" onClick={() => onOpen(record)}>
      <img
        className="scanrow__thumb"
        src={record.imageUri}
        alt=""
        style={{ background: disease.swatch }}
      />
      <span className="scanrow__body">
        <span className="scanrow__name">
          <span className="scanrow__dot" style={{ background: tint }} />
          {disease.name}
        </span>
        <span className="scanrow__meta">
          {Math.round(record.confidence * 100)}% · {WHEN.format(new Date(record.scannedAt))}
          {record.demo ? " · demo" : ""}
        </span>
        {uncertain ? <span className="scanrow__flag">Low confidence</span> : null}
      </span>
      <span className="scanrow__chevron">
        <Icon name="chevron-right" size={18} />
      </span>
    </button>
  );
}
