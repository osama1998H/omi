export type OmiStatus = {
  running: boolean;
  mode: "quick" | "full";
  elapsedSeconds: number;
  estimateSeconds: number | null;
  helpers: number;
  sessionUsd: number | null;
};

declare module "claude-code" {
  interface PluginState {
    omi: { status: OmiStatus | null };
  }
}
