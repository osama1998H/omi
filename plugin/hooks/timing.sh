#!/bin/sh
exec awk -v project="$CLAUDE_PROJECT_DIR" '
function field(name,   pattern) {
  pattern = "\"" name "\"[ ]*:[ ]*\"[^\"]*\""
  if (!match(payload, pattern)) return ""
  value = substr(payload, RSTART, RLENGTH)
  sub(/^"[^"]*"[ ]*:[ ]*"/, "", value)
  sub(/"$/, "", value)
  gsub(/\\/, "", value)
  return substr(value, 1, 200)
}
{ payload = payload $0 }
END {
  dir = project != "" ? project : field("cwd")
  if (dir == "") exit 0
  log_dir = dir "/.omi"
  if (system("test -d \"" log_dir "\"") != 0) {
    if (system("mkdir -p \"" log_dir "\" 2>/dev/null") != 0) exit 0
    exclude = dir "/.git/info/exclude"
    system("test -f \"" exclude "\" && ! grep -qx \".omi/\" \"" exclude "\" && printf \".omi/\\n\" >> \"" exclude "\"")
  }
  srand(); now = srand()
  event = field("hook_event_name")
  if (event == "UserPromptSubmit" && index(field("prompt"), "<task-notification>") == 1) event = "TaskNotification"
  printf "{\"t\":%d,\"event\":\"%s\",\"session\":\"%s\",\"tool\":\"%s\",\"tool_use_id\":\"%s\",\"agent_id\":\"%s\",\"agent\":\"%s\",\"model\":\"%s\",\"desc\":\"%s\"}\n", \
    now, event, field("session_id"), field("tool_name"), field("tool_use_id"), field("agent_id"), (field("subagent_type") != "" ? field("subagent_type") : field("agent_type")), field("model"), field("description") >> (log_dir "/timings.jsonl")
}'
