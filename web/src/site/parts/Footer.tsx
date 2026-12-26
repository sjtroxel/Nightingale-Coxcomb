import { HELP } from "../routes";
import type { Say } from "../words";

export function Footer({ say }: { say: Say }) {
  return (
    <footer>
      <p>{say("independence")}</p>
      <p>
        <a href={HELP}>{say("footer-help")}</a>
      </p>
    </footer>
  );
}
