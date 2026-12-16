// Projections › Long term (requirements 14.11 to 14.18; docs/projections.md): net worth and
// each part over 5, 10 or 20 years, with a low and high range. Piece E builds it out.

import type { LongTerm } from "../api/client";
import { Panel } from "../components/Panel";

export interface LongTermScreenProps {
  longTerm: LongTerm;
}

export function LongTermScreen({ longTerm }: LongTermScreenProps) {
  return <Panel title="Long term">{longTerm.points.length === 0 && <p>Nothing to project yet.</p>}</Panel>;
}
