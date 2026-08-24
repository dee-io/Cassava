/** Tab 3 — the five conditions, read before scouting rather than after. */

import type { JSX } from "react";

import { Card } from "../components/Card";
import { BulletRow } from "../components/Rows";
import { UrgencyBadge, urgencyColor } from "../components/UrgencyBadge";
import { DISEASES, DISEASE_ORDER } from "../constants/diseases";
import { colors } from "../theme";

export function GuideScreen(): JSX.Element {
  return (
    <div className="stack">
      <p className="body muted">
        The five conditions this app can recognise. Read them before scouting so you know
        what the model is looking for.
      </p>

      <div className="stack guide-grid">
        {DISEASE_ORDER.map((code) => {
          const disease = DISEASES[code];
          const accent = disease.healthy ? colors.healthy : urgencyColor(disease.urgency);

          return (
            <Card key={code} accent={accent}>
              <div className="stack stack--tight">
                <h2 className="heading">{disease.fullName}</h2>
                <UrgencyBadge urgency={disease.urgency} />
                <p className="caption muted">{disease.summary}</p>
                <p className="overline muted" style={{ marginTop: 6 }}>
                  On the leaf
                </p>
                <ul className="card__list">
                  {disease.symptoms.map((symptom) => (
                    <BulletRow key={symptom} text={symptom} tint={accent} />
                  ))}
                </ul>
              </div>
            </Card>
          );
        })}
      </div>

      <p className="caption muted">
        CassavaGuard supports your judgement; it does not replace it. For a widespread or
        severe outbreak, contact your local agricultural extension officer before applying
        any chemical treatment.
      </p>
    </div>
  );
}
