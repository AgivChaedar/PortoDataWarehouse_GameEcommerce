# Command output

Command output here is condensed to save tokens, keeping every signal and
dropping costly noise. Treat it as the complete result: run commands
normally, and batch related commands into one call to avoid extra turns.
Truncated results state their recovery path in their own output. `rtk proxy
<cmd>` bypasses filtering and is not a token-saving mode. Use it only when
output is unusable (unexpectedly empty, inconsistent with exit code, or
garbled) or when you need details the filter removed. For unsupported
commands, run the original command and limit output safely when possible.
