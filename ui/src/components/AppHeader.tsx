// The app header (requirements 7.10 and 7.11): the icon and name, the
// sections as plain words with the current one underlined, a double rule under
// the top line, which profile is open, and below the rule the views of the
// current section. A section with a single view lists no views there; the row
// then holds only that section's own controls, such as the Overview's periods.
// The header is the fixed part of the page: it stays at the top while the
// content scrolls, and publishes its height as --header-height so that a
// control reached by Tab scrolls into view below it (base.css).

import { useEffect, useRef } from "react";
import type { MouseEvent, ReactNode } from "react";

import { AppIcon } from "./AppIcon";
import { GearIcon, PadlockIcon } from "./HeaderIcons";
import { IconButton } from "./IconButton";
import styles from "./AppHeader.module.css";

export interface NavView {
  id: string;
  label: string;
}

export interface NavSection {
  id: string;
  label: string;
  /** The ways of looking at this section's data. */
  views: NavView[];
}

export interface AppHeaderProps {
  /** The app's name, shown beside the icon. */
  name?: string;
  /** The name of the open profile, or null when none is open. */
  profile: string | null;
  /** The app's sections. With none, the header shows no menu. */
  sections?: NavSection[];
  /** The id of the section that is open. */
  currentSection?: string;
  /** The id of the view that is open. */
  currentView?: string;
  /** Called when a section or view is chosen. */
  onNavigate?: (sectionId: string, viewId?: string) => void;
  /** Called when Lock is chosen. Lock is offered while a profile is open (requirement 8.14). */
  onLock?: () => void;
  /** Controls shown at the right of the views row, such as a month stepper. */
  controls?: ReactNode;
  /**
   * Settings: not a tab, but reached from the gear beside Lock. Its views
   * show below the rule when `currentSection` is its id.
   */
  settings?: NavSection;
  /** Shown at the right of the top line, before the profile: the refresh line. */
  status?: ReactNode;
}

export function AppHeader({
  name = "Household",
  profile,
  sections = [],
  currentSection,
  currentView,
  onNavigate,
  onLock,
  controls,
  settings,
  status,
}: AppHeaderProps) {
  const inSettings = settings !== undefined && currentSection === settings.id;
  const section = inSettings ? settings : sections.find((candidate) => candidate.id === currentSection);
  const views = section?.views ?? [];
  const headerRef = useRef<HTMLElement>(null);

  // The header wraps in a narrow window, so its height is measured, not fixed.
  useEffect(() => {
    const header = headerRef.current;
    if (!header || typeof ResizeObserver === "undefined") return;
    const root = document.documentElement;
    const measure = () => root.style.setProperty("--header-height", `${header.getBoundingClientRect().height}px`);
    const observer = new ResizeObserver(measure);
    observer.observe(header);
    measure();
    return () => {
      observer.disconnect();
      root.style.removeProperty("--header-height");
    };
  }, []);

  const choose = (sectionId: string, viewId?: string) => (event: MouseEvent) => {
    if (!onNavigate) return;
    event.preventDefault();
    onNavigate(sectionId, viewId);
  };

  return (
    <header ref={headerRef} className={styles.header} data-fixed="true">
      <div className={styles.masthead}>
        <div className={styles.left}>
          <div className={styles.brand}>
            <AppIcon size={26} />
            <h1 className={styles.name}>{name}</h1>
          </div>
          {sections.length > 0 && (
            <nav aria-label="Sections" className={styles.tabs}>
              {sections.map(({ id, label }) => (
                <a
                  key={id}
                  href={`#${id}`}
                  className={styles.tab}
                  aria-current={id === currentSection ? "page" : undefined}
                  onClick={choose(id)}
                >
                  {label}
                </a>
              ))}
            </nav>
          )}
        </div>
        <div className={styles.right}>
          {status}
          {status && <span aria-hidden="true" className={styles.divider} />}
          <span className={styles.profile}>
            {profile === null ? "no profile open" : `${profile} profile`}, read-only
          </span>
          {profile !== null && (settings || onLock) && (
            <span className={styles.buttons}>
              {settings && (
                <IconButton label={settings.label} current={inSettings} onClick={() => onNavigate?.(settings.id)}>
                  <GearIcon />
                </IconButton>
              )}
              {onLock && (
                <IconButton label="Lock" onClick={onLock}>
                  <PadlockIcon />
                </IconButton>
              )}
            </span>
          )}
        </div>
      </div>

      {(views.length > 1 || controls) && (
        <div className={styles.viewsRow}>
          {section && views.length > 1 ? (
            <nav aria-label="Views" className={styles.views}>
              {views.map(({ id, label }) => (
                <a
                  key={id}
                  href={`#${section.id}/${id}`}
                  className={styles.view}
                  aria-current={id === currentView ? "page" : undefined}
                  onClick={choose(section.id, id)}
                >
                  {label}
                </a>
              ))}
            </nav>
          ) : null}
          {controls}
        </div>
      )}
    </header>
  );
}
