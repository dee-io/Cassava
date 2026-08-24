/** Tab 2 — every scan taken in this browser. */

import { useEffect, useState, type JSX } from "react";

import { Icon } from "../components/Icon";
import { ScanRow } from "../components/ScanRow";
import { clearHistory, loadHistory, summarise } from "../services/history";
import type { ScanRecord } from "../services/types";
import { colors } from "../theme";

export function HistoryScreen({
  onOpen,
}: {
  onOpen: (record: ScanRecord) => void;
}): JSX.Element {
  const [history, setHistory] = useState<ScanRecord[]>([]);
  const [confirming, setConfirming] = useState(false);

  useEffect(() => {
    let active = true;
    void loadHistory().then((records) => {
      if (active) setHistory(records);
    });
    return () => {
      active = false;
    };
  }, []);

  const stats = summarise(history);

  const clear = () => {
    void clearHistory().then(() => {
      setHistory([]);
      setConfirming(false);
    });
  };

  return (
    <div className="stack">
      <div className="stats">
        <div className="stat">
          <div className="stat__value">{stats.total}</div>
          <div className="caption muted">Scans</div>
        </div>
        <div className="stat">
          <div className="stat__value" style={{ color: colors.healthy }}>
            {stats.healthy}
          </div>
          <div className="caption muted">Healthy</div>
        </div>
        <div className="stat">
          <div className="stat__value" style={{ color: colors.danger }}>
            {stats.diseased}
          </div>
          <div className="caption muted">Diseased</div>
        </div>
      </div>

      {history.length > 0 && !confirming ? (
        <button type="button" className="button button--danger" onClick={() => setConfirming(true)}>
          <Icon name="trash" size={15} />
          Clear all
        </button>
      ) : null}

      {confirming ? (
        <div className="banner banner--danger" role="alertdialog" aria-label="Clear all scans">
          <span className="banner__icon">
            <Icon name="alert" size={18} />
          </span>
          <span className="stack stack--tight" style={{ flex: 1 }}>
            <strong>Clear all {stats.total} scans? This cannot be undone.</strong>
            <span style={{ display: "flex", gap: 8 }}>
              <button type="button" className="button" style={{ width: "auto", minHeight: 40 }} onClick={clear}>
                Clear all
              </button>
              <button
                type="button"
                className="button button--secondary"
                style={{ width: "auto", minHeight: 40 }}
                onClick={() => setConfirming(false)}
              >
                Keep them
              </button>
            </span>
          </span>
        </div>
      ) : null}

      {history.length === 0 ? (
        <div className="empty">
          <Icon name="leaf" size={34} />
          <p className="heading" style={{ color: colors.text }}>
            No scans yet
          </p>
          <p className="caption" style={{ maxWidth: 280 }}>
            Scans you take are saved here on the device, so you can compare a plant against
            how it looked last week.
          </p>
        </div>
      ) : (
        <div className="scanlist">
          {history.map((record) => (
            <ScanRow key={record.id} record={record} onOpen={onOpen} />
          ))}
        </div>
      )}
    </div>
  );
}
