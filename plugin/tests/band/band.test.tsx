import { expect, test } from "claude-code/testing";

const BAND = {
  plugin: "omi",
  component: "AbovePrompt",
  props: { hasSurvey: false, isCollapsed: false, isWorking: true, maxRows: 3 },
} as const;

test("the band shows after a prompt", async ($, on) => {
  on("session.start", (_, e) => ({ cwd: e.cwd }));
  on("prompt.submit", (_, e) => ({ text: e.text }));
  on("clock.now", () => ({ value: 1000 }));
  on("clock.every", () => ({ value: undefined }));
  await $.session.start({ cwd: "/tmp", surface: "terminal", isInteractive: true });
  await $.prompt.submit({ text: "hello" });
  for (const surface of ["terminal", "desktop"] as const) {
    const ui = await $.ui.mount({ ...BAND, surface });
    const row = await ui.find({ type: "Text", text: /omi/ });
    expect(row?.text).toMatch(/omi quick/);
    await ui.unmount();
  }
});
