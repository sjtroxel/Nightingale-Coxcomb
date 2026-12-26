import type { ReactNode } from "react";
import type { Build } from "../../build";
import { MAIN_ID } from "../routes";
import type { Say } from "../words";
import { Footer } from "./Footer";
import { Head } from "./Head";
import type { Assets, PageHead } from "./Head";
import { Header } from "./Header";
import type { PictureKind } from "./Picture";

export interface FrameProps {
  say: Say;
  path: string;
  page: PageHead;
  assets: Assets;
  build: Build;
  picture: PictureKind | null;
  /** 1140 px wide on home and trial pages, 900 px elsewhere. */
  wide: boolean;
  children: ReactNode;
}

/** The whole document around a page's words. */
export function Frame({ say, path, page, assets, build, picture, wide, children }: FrameProps) {
  return (
    <html lang="en">
      <Head page={page} assets={assets} build={build} />
      <body>
        <a className="skip" href={`#${MAIN_ID}`}>
          {say("skip-link")}
        </a>
        <Header say={say} path={path} picture={picture} />
        <main
          id={MAIN_ID}
          className={["sheet", wide && "sheet-wide", picture && `under-${picture}`].filter(Boolean).join(" ")}
          tabIndex={-1}
        >
          {children}
        </main>
        <Footer say={say} />
      </body>
    </html>
  );
}
