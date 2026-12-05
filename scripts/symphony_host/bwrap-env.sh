#!/usr/bin/env bash
# Gemeinsame bwrap-Argumente für Symphony auf dem Pilot-Host (ENG-003).
# Ohne Root: bwrap mit unprivilegierten User-Namespaces.
# Wird von run-symphony.sh und sandbox-selftest.sh per `source` geladen.
#
# Modell: Das ganze Dateisystem bleibt sichtbar (Binärdateien, Toolchains),
# Credential-Speicher werden mit leerem tmpfs bzw. /dev/null überdeckt.
# Ausnahme: ~/.codex/auth.json bleibt für den Modellzugriff von Codex
# lesbar, aber schreibgeschützt (Restrisiko, siehe docs/symphony/sandbox.md).
# /mnt/bot ist dasselbe Laufwerk wie /home/box und /workspace (/dev/vdb) –
# daher wird /mnt nach --dev-bind / / mit tmpfs überdeckt. Ebenso die
# Host-Laufzeitpfade /opt/sand, /exec-daemon, /pod-daemon und
# /var/lib/sand-box-runtime (Datei: --ro-bind /dev/null).

: "${PILOT_DIR:=/workspace/symphony-pilot}"
: "${GMV_HOME:=/home/box}"

# --unshare-pid (Samira, Review #172, Pflicht b): eigener PID-Namespace. Stirbt der
# bwrap-Prozess (TERM, KILL, Wächter weg), beendet der Kernel alle Prozesse darin;
# Enkel überleben nicht als Waisen. Ohne das reichte --die-with-parent nur für das
# direkte Kind. /proc wird danach neu gemountet (--proc) und zeigt nur den Namespace.
gmv_bwrap_args() {
  local args=(
    --die-with-parent
    --new-session
    --unshare-pid
    --dev-bind / /
    --proc /proc
    --tmpfs /tmp
  )
  # Nur wenn der Pfad existiert, und erst nach --dev-bind / /.
  local runtime_masks=(
    /mnt
    /opt/sand
    /exec-daemon
    /pod-daemon
    /var/lib/sand-box-runtime
  )
  local p
  for p in "${runtime_masks[@]}"; do
    if [ -d "$p" ] && [ ! -L "$p" ]; then
      args+=(--tmpfs "$p")
    elif [ -e "$p" ] || [ -L "$p" ]; then
      args+=(--ro-bind /dev/null "$p")
    fi
  done
  local mask_dirs=(
    "$GMV_HOME/secrets"
    "$GMV_HOME/.config/gh"
    "$GMV_HOME/.config/google-chrome"
    "$GMV_HOME/.cursor"
    "$GMV_HOME/agent-data"
    "$GMV_HOME/sand-data"
    "$GMV_HOME/chrome-profile"
    "$GMV_HOME/cli-config"
    "$GMV_HOME/Downloads"
    /cursor
  )
  local d seen=" "
  for d in "${mask_dirs[@]}"; do
    [ -d "$d" ] || continue
    d=$(readlink -f "$d")  # bwrap kann nicht auf Symlinks mounten
    case "$seen" in *" $d "*) continue ;; esac
    seen+="$d "
    args+=(--tmpfs "$d")
  done
  local mask_files=(
    "$GMV_HOME/.gitconfig"
    "$GMV_HOME/.git-credentials"
    "$GMV_HOME/.netrc"
    "$GMV_HOME/.sand-onepassword-extension-enabled"
  )
  local f
  for f in "${mask_files[@]}"; do
    [ -e "$f" ] && args+=(--ro-bind /dev/null "$(readlink -f "$f")")
  done
  # /workspace: nur das Pilot-Verzeichnis bleibt sichtbar.
  args+=(--tmpfs /workspace --bind "$PILOT_DIR" "$PILOT_DIR")
  # ~/.codex: leer und beschreibbar (sitzungslokal), nur auth.json eingeblendet,
  # und zwar schreibgeschützt (--ro-bind): Aus dem Namespace kann die Anmeldung
  # nicht verändert oder ersetzt werden. Lesbar bleibt sie (Restrisiko, siehe
  # docs/symphony/sandbox.md). Muss Codex das Token erneuern, schlägt das im
  # Namespace fehl (fail-closed); erneuert wird außerhalb per `codex login`.
  args+=(--tmpfs "$GMV_HOME/.codex")
  if [ -f "$GMV_HOME/.codex/auth.json" ]; then
    args+=(--ro-bind "$GMV_HOME/.codex/auth.json" "$GMV_HOME/.codex/auth.json")
  fi
  printf '%s\0' "${args[@]}"
}
