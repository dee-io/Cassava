import type { CSSProperties, JSX, ReactNode } from "react";

/** A titled white panel — the unit every screen is built from. */
export function Card({
  title,
  accent,
  className = "",
  children,
}: {
  title?: string;
  /** Draws a coloured spine down the left edge. */
  accent?: string;
  className?: string;
  children: ReactNode;
}): JSX.Element {
  const style = accent ? ({ "--cg-accent": accent } as CSSProperties) : undefined;
  return (
    <section className={`card ${accent ? "card--accent" : ""} ${className}`} style={style}>
      {title ? <h2 className="card__title">{title}</h2> : null}
      {children}
    </section>
  );
}
