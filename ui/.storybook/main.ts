// Settings for the living style guide (Storybook). See docs/style-guide.md.

import type { StorybookConfig } from "@storybook/react-vite";

const config: StorybookConfig = {
  // Every component keeps its catalogue entry beside it, as Name.stories.tsx.
  stories: ["../src/**/*.stories.@(ts|tsx)"],
  addons: ["@storybook/addon-docs", "@storybook/addon-a11y"],
  framework: { name: "@storybook/react-vite", options: {} },
  // The guide stays on this PC (requirement 7.16): no usage reports are sent.
  core: { disableTelemetry: true },
};

export default config;
