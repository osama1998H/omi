import { atom, read, update } from "claude-code";
import type { EngineInterface, Register, Timer } from "claude-code";

import type { OmiStatus } from "../../types";

const status = atom({ plugin: "omi", key: "status" } as const, null);

function clock(seconds: number): string {
  const whole = Math.max(0, Math.round(seconds));
  return whole < 60 ? `${whole}s` : `${Math.floor(whole / 60)}m${String(whole % 60).padStart(2, "0")}s`;
}

async function estimateSince($: EngineInterface, since: number): Promise<number | null> {
  try {
    const file = `${await $.session.cwd()}/.omi/current-estimate.json`;
    if (!(await $.fs.exists(file))) return null;
    const saved = JSON.parse(await $.fs.read(file)) as { seconds: number; writtenAt: number };
    return saved.writtenAt * 1000 >= since ? saved.seconds : null;
  } catch {
    return null;
  }
}

async function sessionUsd($: EngineInterface): Promise<number | null> {
  try {
    return (await $.session.usage()).cost?.usd ?? null;
  } catch {
    return null;
  }
}

export const register: Register = (on) => {
  let startedAt = 0;
  let ticker: Timer | null = null;

  on("prompt.submit", async ($, e, next) => {
    startedAt = await $.clock.now();
    await update($, status, () => ({ running: true, mode: "quick", elapsedSeconds: 0, estimateSeconds: null, helpers: 0, sessionUsd: null }) as OmiStatus);
    ticker?.cancel();
    ticker = $.clock.every(1000, async () => {
      const elapsedSeconds = ((await $.clock.now()) - startedAt) / 1000;
      const estimateSeconds = await estimateSince($, startedAt);
      await update($, status, (current) => (current ? { ...current, elapsedSeconds, estimateSeconds: estimateSeconds ?? current.estimateSeconds } : current));
    });
    return next(e);
  });

  on("tool.call", async ($, e, next) => {
    const isRoadmap = e.tool === "Skill" && String((e as { skill?: unknown }).skill ?? "").endsWith("roadmap");
    const isHelper = e.tool === "Agent";
    if (isRoadmap || isHelper) {
      await update($, status, (current) =>
        current ? { ...current, mode: isRoadmap ? "full" : current.mode, helpers: current.helpers + (isHelper ? 1 : 0) } : current,
      );
    }
    return next(e);
  });

  on("turn.complete", async ($, e, next) => {
    ticker?.cancel();
    ticker = null;
    const elapsedSeconds = ((await $.clock.now()) - startedAt) / 1000;
    const usd = await sessionUsd($);
    await update($, status, (current) => (current ? { ...current, running: false, elapsedSeconds, sessionUsd: usd } : current));
    return next(e);
  });

  on("ui.render", { component: "AbovePrompt" }, async ($, e, next) => {
    const current = await read($, status);
    if (e.props.hasSurvey || current === null) return next(e);
    const { Box, Text } = $.ui.resolve(e);
    const timing = current.estimateSeconds === null
      ? clock(current.elapsedSeconds)
      : `${clock(current.elapsedSeconds)} / ≈${clock(current.estimateSeconds)}`;
    const parts = [
      `omi ${current.mode}`,
      `${current.running ? "working" : "last turn"} ${timing}`,
      current.helpers ? `${current.helpers} helper${current.helpers > 1 ? "s" : ""}` : null,
      current.sessionUsd === null ? null : `session $${current.sessionUsd.toFixed(2)}`,
    ].filter(Boolean);
    return (
      <Box>
        <Text dimColor>{parts.join("  ·  ")}</Text>
      </Box>
    );
  });
};
