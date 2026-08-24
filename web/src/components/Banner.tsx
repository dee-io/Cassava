import type { JSX, ReactNode } from "react";

import { Icon, type IconName } from "./Icon";

export type BannerTone = "info" | "warn" | "danger" | "healthy";

const DEFAULT_ICON: Record<BannerTone, IconName> = {
  info: "info",
  warn: "alert",
  danger: "alert",
  healthy: "check",
};

/** A coloured strip that explains something about the result in one sentence. */
export function Banner({
  tone,
  icon,
  children,
}: {
  tone: BannerTone;
  icon?: IconName;
  children: ReactNode;
}): JSX.Element {
  return (
    <div className={`banner banner--${tone}`} role="note">
      <span className="banner__icon">
        <Icon name={icon ?? DEFAULT_ICON[tone]} size={18} />
      </span>
      <span>{children}</span>
    </div>
  );
}
