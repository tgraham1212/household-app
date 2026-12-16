// Projections › Monthly (requirements 14.1 to 14.10; docs/projections.md): a usual month,
// the cushion, cash over the next 12 months and the one-time costs. Piece D builds it out.

import type { Monthly } from "../api/client";
import { Panel } from "../components/Panel";

export interface MonthlyScreenProps {
  monthly: Monthly;
}

export function MonthlyScreen({ monthly }: MonthlyScreenProps) {
  return <Panel title="Monthly">{monthly.usual === null && <p>Not yet a whole month of history.</p>}</Panel>;
}
