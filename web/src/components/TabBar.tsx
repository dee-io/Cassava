import type { JSX } from "react";

import type { Tab } from "../navigation";
import { Icon, type IconName } from "./Icon";

const TABS: Array<{ tab: Tab; label: string; icon: IconName }> = [
  { tab: "scan", label: "Scan", icon: "scan" },
  { tab: "history", label: "History", icon: "clock" },
  { tab: "guide", label: "Guide", icon: "bookmark" },
];

export function TabBar({
  active,
  onSelect,
}: {
  active: Tab;
  onSelect: (tab: Tab) => void;
}): JSX.Element {
  return (
    <nav className="tabbar" aria-label="Main">
      {TABS.map(({ tab, label, icon }) => (
        <button
          key={tab}
          type="button"
          className="tabbar__tab"
          aria-current={tab === active ? "page" : undefined}
          onClick={() => onSelect(tab)}
        >
          <Icon name={icon} size={22} />
          <span>{label}</span>
        </button>
      ))}
    </nav>
  );
}
