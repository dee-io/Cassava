import type { JSX, ReactNode } from "react";

import { Icon } from "./Icon";

/** The dark green bar at the top of every screen. */
export function ScreenHeader({
  title,
  onBack,
  slot,
}: {
  title: string;
  onBack?: () => void;
  slot?: ReactNode;
}): JSX.Element {
  return (
    <header className="header">
      <div className="header__inner">
        {onBack ? (
          <button type="button" className="header__back" aria-label="Back" onClick={onBack}>
            <Icon name="chevron-left" size={22} />
          </button>
        ) : null}
        <h1 className="header__title">{title}</h1>
        {slot ? <div className="header__slot">{slot}</div> : null}
      </div>
    </header>
  );
}
