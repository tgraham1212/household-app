// What every catalogue entry is drawn with: the same tokens, typefaces and
// page-wide styles the app loads.

import type { Preview } from "@storybook/react-vite";

import "../src/styles";

const preview: Preview = {
  parameters: {
    layout: "fullscreen",
    controls: { expanded: true },
  },
};

export default preview;
