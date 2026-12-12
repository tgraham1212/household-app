// Everything the look needs, loaded once: the tokens, the two typefaces and
// the page-wide styles. The app (main.tsx) and the living style guide
// (.storybook/preview.ts) both load this file, so they always match.
//
// The typefaces are bundled with the app (requirement 5.7): these imports copy
// the font files into the build, and nothing is fetched from outside.

import "./tokens/tokens.css";

import "@fontsource/zilla-slab/500.css";
import "@fontsource/zilla-slab/600.css";
import "@fontsource/encode-sans-semi-condensed/400.css";
import "@fontsource/encode-sans-semi-condensed/500.css";
import "@fontsource/encode-sans-semi-condensed/600.css";

import "./base.css";
