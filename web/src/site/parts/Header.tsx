import { ABOUT, FIND_LINK, HELP, HOME, STORIES_LINK } from "../routes";
import type { Say } from "../words";
import { Picture } from "./Picture";
import type { PictureKind } from "./Picture";

/**
 * The page's banner: the site's name, four links and the morning and night switch, laid over the lit window's picture
 * on home, story and trial pages, and on plain ground elsewhere. On the home page the name is the page's one main
 * heading (his decision, Part A doc section 14.1); elsewhere it is a link home and the page has its own.
 *
 * The switch is `hidden` in the HTML: the script shows it, so a reader without JavaScript sees no dead button and still
 * gets the device's setting. Its two words reach the script through data attributes.
 *
 * The picture is inside the banner, so that it sits in a landmark of the page.
 */
export function Header({ say, path, picture }: { say: Say; path: string; picture: PictureKind | null }) {
  const current = (to: string) => (path === to ? ("page" as const) : undefined);
  return (
    <header className={picture === null ? "banner" : "banner over"}>
      <div className="site">
        {path === HOME ? (
          <h1 className="name">{say("site-name")}</h1>
        ) : (
          <p className="name">
            <a href={HOME}>{say("site-name")}</a>
          </p>
        )}
        <div className="end">
          <nav>
            <a href={FIND_LINK}>{say("nav-find")}</a>
            <a href={STORIES_LINK}>{say("nav-stories")}</a>
            <a href={HELP} aria-current={current(HELP)}>
              {say("nav-help")}
            </a>
            <a href={ABOUT} aria-current={current(ABOUT)}>
              {say("nav-about")}
            </a>
          </nav>
          <button
            type="button"
            className="switch"
            data-morning={say("switch-morning")}
            data-night={say("switch-night")}
            hidden
          >
            {say("switch-night")}
          </button>
        </div>
      </div>
      {picture !== null && <Picture say={say} kind={picture} />}
    </header>
  );
}
