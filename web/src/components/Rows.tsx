import type { CSSProperties, JSX } from "react";

import { Icon } from "./Icon";

/** A capture tip — the difference between a usable photo and a guess. */
export function TipRow({ text }: { text: string }): JSX.Element {
  return (
    <li className="row">
      <span className="row__icon">
        <Icon name="check" size={17} />
      </span>
      <span>{text}</span>
    </li>
  );
}

/** A symptom or an action, tinted by how urgent the condition is. */
export function BulletRow({ text, tint }: { text: string; tint?: string }): JSX.Element {
  const style = tint ? ({ "--cg-accent": tint } as CSSProperties) : undefined;
  return (
    <li className="row">
      <span className="row__dot" style={style} />
      <span>{text}</span>
    </li>
  );
}
