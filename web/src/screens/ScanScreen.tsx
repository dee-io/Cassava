/** Tab 1 — capture a leaf. */

import { useEffect, useRef, useState, type JSX } from "react";

import { ActionButton } from "../components/ActionButton";
import { Banner } from "../components/Banner";
import { CameraSheet } from "../components/CameraSheet";
import { Card } from "../components/Card";
import { TipRow } from "../components/Rows";
import { CAPTURE_TIPS } from "../constants/diseases";
import { getClassifier, type ClassifierStatus } from "../services/classifier";

/** A live viewfinder needs both the API and a secure origin to work. */
function cameraSupported(): boolean {
  return (
    typeof navigator !== "undefined" &&
    Boolean(navigator.mediaDevices?.getUserMedia) &&
    window.isSecureContext
  );
}

export function ScanScreen({ onImage }: { onImage: (image: Blob) => void }): JSX.Element {
  const [status, setStatus] = useState<ClassifierStatus>("loading");
  const [camera, setCamera] = useState(false);
  const fileRef = useRef<HTMLInputElement>(null);
  const cameraFileRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    // Warm the model so the first real scan is not the slow one.
    let active = true;
    void getClassifier()
      .load()
      .then(() => {
        if (active) setStatus(getClassifier().status);
      });
    return () => {
      active = false;
    };
  }, []);

  const openCamera = () => {
    if (cameraSupported()) setCamera(true);
    else cameraFileRef.current?.click();
  };

  const handleFile = (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    // Reset so picking the same file twice still fires a change event.
    event.target.value = "";
    if (file) onImage(file);
  };

  return (
    <>
      <div className="stack">
        <div className="stack stack--tight">
          <h2 className="display">Diagnose a cassava leaf</h2>
          <p className="body muted">Analysis runs entirely on this phone. No network needed.</p>
        </div>

        {status === "demo" ? (
          <Banner tone="warn">
            <strong>Demo mode — no trained model.</strong> Results are placeholders, not
            diagnoses, until a model is exported into <code>public/model/</code>.
          </Banner>
        ) : null}

        <div className="actions">
          <ActionButton label="Photograph a leaf" icon="camera" tall onClick={openCamera} />
          <ActionButton
            label="Choose an existing photo"
            icon="image"
            variant="secondary"
            tall
            onClick={() => fileRef.current?.click()}
          />
        </div>

        <Card title="For an accurate reading">
          <ul className="card__list">
            {CAPTURE_TIPS.map((tip) => (
              <TipRow key={tip} text={tip} />
            ))}
          </ul>
        </Card>

        {status === "ready" ? (
          <p className="caption muted center">
            Model loaded in this browser — scans keep working with the network off.
          </p>
        ) : null}

        <input
          ref={fileRef}
          type="file"
          accept="image/*"
          className="visually-hidden"
          onChange={handleFile}
        />
        <input
          ref={cameraFileRef}
          type="file"
          accept="image/*"
          capture="environment"
          className="visually-hidden"
          onChange={handleFile}
        />
      </div>

      {camera ? (
        <CameraSheet
          onCapture={(photo) => {
            setCamera(false);
            onImage(photo);
          }}
          onFallback={() => {
            setCamera(false);
            fileRef.current?.click();
          }}
          onClose={() => setCamera(false)}
        />
      ) : null}
    </>
  );
}
