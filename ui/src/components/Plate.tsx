// The layout of every screen shown while no profile is open (requirement
// 7.17): the app's icon and name, centred, standing on the double rule, with
// the screen's heading and fields below. There is no app header.

import type { ReactNode } from "react";

import { AppIcon } from "./AppIcon";
import styles from "./Plate.module.css";

export interface PlateProps {
  /** The app's name, shown under the icon. */
  name?: string;
  /** What this screen is for, such as "New profile". */
  heading?: string;
  /** How wide the column is: most screens are narrow; the recovery key needs room. */
  width?: "narrow" | "medium" | "wide";
  children: ReactNode;
}

export function Plate({ name = "Household", heading, width = "narrow", children }: PlateProps) {
  return (
    <main className={styles.page}>
      <div className={styles.plate} data-width={width}>
        <div className={styles.head}>
          <AppIcon size={64} />
          <h1 className={styles.name}>{name}</h1>
        </div>
        {heading && <h2 className={styles.heading}>{heading}</h2>}
        {children}
      </div>
    </main>
  );
}
