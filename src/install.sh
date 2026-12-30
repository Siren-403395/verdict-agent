#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VERDICT_AGENT_HOME="${VERDICT_AGENT_HOME:-$HOME/.verdict-agent}"
BIN_DIR="${BIN_DIR:-$HOME/.local/bin}"

mkdir -p "$VERDICT_AGENT_HOME" "$BIN_DIR"

# Copy runtime payload cleanly without mutating user runs/checkpoints
rm -rf "$VERDICT_AGENT_HOME/bin" "$VERDICT_AGENT_HOME/lib" "$VERDICT_AGENT_HOME/harness" "$VERDICT_AGENT_HOME/web"
cp -R "$SCRIPT_DIR/bin" "$VERDICT_AGENT_HOME/bin"
cp -R "$SCRIPT_DIR/lib" "$VERDICT_AGENT_HOME/lib"
cp -R "$SCRIPT_DIR/harness" "$VERDICT_AGENT_HOME/harness"
cp -R "$SCRIPT_DIR/web" "$VERDICT_AGENT_HOME/web"
cp "$SCRIPT_DIR/agent.yaml" "$VERDICT_AGENT_HOME/agent.yaml"

chmod +x "$VERDICT_AGENT_HOME/bin/verdict-agent"

cat > "$BIN_DIR/verdict-agent" <<EOF
#!/usr/bin/env bash
export VERDICT_AGENT_HOME="$VERDICT_AGENT_HOME"
exec "$VERDICT_AGENT_HOME/bin/verdict-agent" "\$@"
EOF
chmod +x "$BIN_DIR/verdict-agent"

echo "Installed verdict-agent to $VERDICT_AGENT_HOME"
echo "Executable linked at $BIN_DIR/verdict-agent"
"$BIN_DIR/verdict-agent" --version
