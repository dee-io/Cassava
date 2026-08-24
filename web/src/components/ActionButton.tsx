import type { JSX } from "react";

import { Icon, type IconName } from "./Icon";

/** The primary control on a screen. Tall variant is the pair on the scan tab. */
export function ActionButton({
  label,
  icon,
  variant = "primary",
  tall = false,
  busy = false,
  disabled = false,
  onClick,
}: {
  label: string;
  icon?: IconName;
  variant?: "primary" | "secondary";
  tall?: boolean;
  busy?: boolean;
  disabled?: boolean;
  onClick: () => void;
}): JSX.Element {
  return (
    <button
      type="button"
      className={`button ${variant === "secondary" ? "button--secondary" : ""} ${
        tall ? "button--tall" : ""
      }`}
      disabled={disabled || busy}
      onClick={onClick}
    >
      {busy ? (
        <span className="spinner" aria-hidden="true" />
      ) : icon ? (
        <Icon name={icon} size={tall ? 26 : 20} />
      ) : null}
      <span>{label}</span>
    </button>
  );
}
