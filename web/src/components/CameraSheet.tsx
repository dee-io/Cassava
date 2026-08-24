/**
 * The live camera, for the "Photograph a leaf" button.
 *
 * A file input with `capture` hands the job to the phone's camera app, which
 * works but gives the farmer no framing guidance. Where `getUserMedia` is
 * available this shows the viewfinder with the square guide the model actually
 * sees, so what is framed is what is classified. Everywhere else — an insecure
 * origin, a denied permission, a browser without the API — the caller falls
 * back to the file input.
 */

import { useCallback, useEffect, useRef, useState, type JSX } from "react";

import { Icon } from "./Icon";

type Facing = "environment" | "user";

export function CameraSheet({
  onCapture,
  onFallback,
  onClose,
}: {
  onCapture: (photo: Blob) => void;
  /** Camera unusable — let the farmer pick a file instead. */
  onFallback: () => void;
  onClose: () => void;
}): JSX.Element {
  const videoRef = useRef<HTMLVideoElement>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const [facing, setFacing] = useState<Facing>("environment");
  const [error, setError] = useState<string | null>(null);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    let cancelled = false;
    setReady(false);
    setError(null);

    void (async () => {
      try {
        if (!navigator.mediaDevices?.getUserMedia) {
          throw new Error("This browser cannot open the camera from a web page.");
        }
        const stream = await navigator.mediaDevices.getUserMedia({
          video: { facingMode: facing, width: { ideal: 1440 }, height: { ideal: 1440 } },
          audio: false,
        });
        if (cancelled) {
          stream.getTracks().forEach((track) => track.stop());
          return;
        }
        streamRef.current = stream;
        if (videoRef.current) {
          videoRef.current.srcObject = stream;
          await videoRef.current.play().catch(() => undefined);
        }
        setReady(true);
      } catch (caught) {
        if (cancelled) return;
        const name = caught instanceof DOMException ? caught.name : "";
        setError(
          name === "NotAllowedError"
            ? "Camera access was refused. Allow it in the browser's site settings, or choose a photo you have already taken."
            : name === "NotFoundError"
              ? "No camera was found on this device."
              : caught instanceof Error
                ? caught.message
                : "The camera could not be opened.",
        );
      }
    })();

    return () => {
      cancelled = true;
      streamRef.current?.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    };
  }, [facing]);

  const shoot = useCallback(() => {
    const video = videoRef.current;
    if (!video || !video.videoWidth) return;

    const canvas = document.createElement("canvas");
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    const context = canvas.getContext("2d");
    if (!context) {
      setError("This browser did not provide a 2D canvas context.");
      return;
    }
    context.drawImage(video, 0, 0);
    canvas.toBlob(
      (blob) => {
        if (blob) onCapture(blob);
        else setError("The photograph could not be read back from the camera.");
      },
      "image/jpeg",
      0.92,
    );
  }, [onCapture]);

  return (
    <div className="sheet" role="dialog" aria-modal="true" aria-label="Camera">
      <div className="sheet__stage">
        {error ? (
          <div className="sheet__error stack" style={{ padding: 24 }}>
            <p className="body">{error}</p>
            <button type="button" className="button button--secondary" onClick={onFallback}>
              Choose an existing photo
            </button>
          </div>
        ) : (
          <>
            <video
              ref={videoRef}
              className="sheet__video"
              playsInline
              muted
              autoPlay
              aria-label="Camera viewfinder"
            />
            <div className="sheet__frame" aria-hidden="true" />
            <p className="sheet__hint">
              Fill the square with one leaf, held flat, in daylight.
            </p>
          </>
        )}
      </div>

      <div className="sheet__bar">
        <button type="button" className="sheet__text-button" onClick={onClose}>
          Cancel
        </button>
        <button
          type="button"
          className="sheet__shutter"
          aria-label="Take the photograph"
          disabled={!ready || error !== null}
          onClick={shoot}
        />
        <button
          type="button"
          className="sheet__text-button"
          aria-label="Switch camera"
          onClick={() => setFacing((current) => (current === "environment" ? "user" : "environment"))}
        >
          <Icon name="flip" size={22} />
        </button>
      </div>
    </div>
  );
}
