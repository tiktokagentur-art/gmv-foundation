#!/usr/bin/env bash
# Einziger zulässiger Start von Symphony auf dem Pilot-Host (ENG-003).
# Ein Aufruf = genau ein Issue (GMV_SYMPHONY_ISSUE). Parallelität entsteht nur
# über getrennte Aufrufe je Issue; jeder belegt einen Slot im gemeinsamen
# Zähler mit research.sh (max. 10 Läufe Codex+Symphony insgesamt).
#
# 1. Startfreigabe prüfen (GMV_SYMPHONY_START_APPROVED=yes, nur mit CEO-Go).
# 2. Issue prüfen; Einmal-Sperre pro Issue: log/once/issue-<n>.once existiert -> kein Start.
# 3. Quota-Stopp-Marker prüfen (fail-closed, rc=9, docs/symphony/quota-refresh.md).
# 4. Slot im gemeinsamen Zähler belegen (flock auf /workspace/research/.research.lock,
#    Slot-Datei state/slots/<pid>; rc=5, wenn voll). Freigabe beim Beenden (trap).
#    Symphony-Anteil: höchstens gmv.dispatch_gate.max_concurrent aus WORKFLOW.md.
# 4b. Lauf-Verzeichnis runs/issue-<n>/ exklusiv anlegen: eigene WORKFLOW.md (eigenes
#    Tracker-Label gmv-symphony-issue-<n>, eigener workspace.root), logs-root, Protokolle.
#    In bwrap ist nur dieses Verzeichnis beschreibbar (Pilot-Verzeichnis read-only).
#    Vor der Einmal-Sperre: scheitert es, endet nur dieser Start (rc=2), kein symphony-stop.
# 5. Einmal-Sperre per O_EXCL anlegen: bei einem Race gewinnt genau ein Aufruf.
# 6. Allowlist-Egress-Proxy als Nutzerprozess starten (egress-proxy.sh), unter dem
#    Slot-Lock; gestoppt wird er nur, wenn kein Symphony-Slot mehr lebt (run-wave.sh).
# 7. Installation-Token der App gmv-symphony-worker erzeugen (symphony_app_token.py,
#    außerhalb von bwrap, weil nur hier der App-Key lesbar ist).
# 8. Symphony in bwrap starten: App-Key, gh-Konfiguration, Git-Credentials,
#    ~/.codex (außer auth.json, read-only), Browser-/CLI-Profile, /mnt, /cursor und
#    /workspace (außer dem Pilot-Verzeichnis) sind ausgeblendet (bwrap-env.sh).
# 9. Externer Wächter (symphony_watchdog.py) startet Symphony als Kind und stoppt den
#    ganzen Prozessbaum per SIGTERM (SIGKILL nach Frist, danach verifiziert), sobald
#    5M - 300k Tokens erreicht sind, ein zweites Issue, ein zweiter Dispatch oder ein
#    Retry-Zyklus beginnt, der erste Lauf endet oder eine Schleife erkennbar ist.
#    Danach widerruft symphony_app_token.py das Installation-Token.
# 10. Nach dem Lauf: Protokolle auf Quota/Rate-Limit/Auth/Refresh prüfen. Treffer ->
#    ALERTS.log + Stopp-Marker, rc=9, kein Retry. Danach den Ausgang bewerten: nur
#    bekannte Wächter-Stopps gelten als geklärt; jeder unklare Ausgang (auch ein
#    Abbruch nach der Einmal-Sperre) -> ALERTS.log + Lauf-Stopp-Marker, rc=13.
#    Freigabe von Sperren nur manuell und protokolliert (symphony_dispatch_gate.py
#    release), nie aus diesem Skript.
# 9b. Abbruch beendet den ganzen Prozessbaum (Samira, Review #172, Pflicht b): Der
#    Token-/Wächter-Zweig läuft per setsid in einer eigenen Prozessgruppe. Bei TERM/INT/HUP,
#    beim Verlassen des Skripts (EXIT, auch bei fehlendem Verdict) und nach dem regulären
#    Ende wird die Gruppe samt aller Nachkommen mit TERM beendet, nach einer Frist
#    (GMV_KILL_GRACE, Standard 40 s, höchstens 120 s) mit KILL, aber ohne Gruppen-KILL und ohne den
#    Token-Helfer: Der darf nach dem Ende seines Kindes das Token widerrufen (höchstens 75 s, über der Worst-Case-Dauer von revoke()), erst
#    dann wird auch er beendet. Prozesse werden über PID plus Startzeit identifiziert, eine
#    wiederverwendete PID wird nie signalisiert. Danach wird verifiziert, dass
#    nichts übrig ist; blieb etwas übrig, gilt der Ausgang als unklar (rc=13, symphony-stop).
#    Zusätzlich läuft Symphony in bwrap mit --unshare-pid (bwrap-env.sh) und der Wächter
#    beendet seinen Baum selbst bei TERM/INT/HUP.
# Pfade für Slots, Lock, ALERTS.log und Marker sind im Gate fest verdrahtet;
# GMV_SHARED_SLOT_*/GMV_ALERTS_LOG/GMV_QUOTA_STOP/GMV_RUN_STOP mit anderem Wert -> rc=2.
# 11. Guardrail-Flag nur per Opt-in GMV_SYMPHONY_GUARDRAIL_FLAG_APPROVED=yes für
#    genau diesen Aufruf; nie dauerhaft hinterlegt.
# Kein Root, keine Rechteänderung, kein Schreibzugriff auf auth.json.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
# shellcheck source=/dev/null
source "$HERE/bwrap-env.sh"
cd "$PILOT_DIR"
if [ "${GMV_SYMPHONY_START_APPROVED:-}" != "yes" ]; then
  echo "BLOCKED: Symphony-Start nicht freigegeben (GMV_SYMPHONY_START_APPROVED)" >&2
  exit 2
fi
ISSUE="${GMV_SYMPHONY_ISSUE:-}"
if ! [[ "$ISSUE" =~ ^[1-9][0-9]{0,6}$ ]]; then
  echo "BLOCKED: GMV_SYMPHONY_ISSUE fehlt oder ist ungültig" >&2
  exit 2
fi
TOKEN_PY="$HERE/symphony_app_token.py"
[ -f "$TOKEN_PY" ] || TOKEN_PY="$HERE/../symphony_app_token.py"
GATE_PY="$HERE/symphony_dispatch_gate.py"
[ -f "$GATE_PY" ] || GATE_PY="$HERE/../symphony_dispatch_gate.py"
[ -f "$GATE_PY" ] || { echo "BLOCKED: Dispatch-Gate fehlt ($GATE_PY)" >&2; exit 2; }
WATCHDOG="$HERE/symphony_watchdog.py"
[ -f "$WATCHDOG" ] || { echo "BLOCKED: Wächter fehlt ($WATCHDOG)" >&2; exit 2; }
ONCE_DIR="$PILOT_DIR/log/once"
ONCE="$ONCE_DIR/issue-$ISSUE.once"
if [ -e "$ONCE" ]; then
  echo "BLOCKED: Issue #$ISSUE wurde bereits gestartet ($ONCE); kein zweiter Lauf" >&2
  exit 2
fi
python3 "$GATE_PY" quota-check || exit $?
SLOT_HELD=0
ONCE_TAKEN=0
VERDICT_DONE=0
WD_LOG=""
CHILD=""
PGID=""
GROUP_OK=0
TREE_KILLED=0
LEFTOVER=0
KILL_GRACE="${GMV_KILL_GRACE:-40}"
if ! [[ "$KILL_GRACE" =~ ^[0-9]{1,3}$ ]] || [ "$KILL_GRACE" -lt 1 ] || [ "$KILL_GRACE" -gt 120 ]; then
  KILL_GRACE=40
fi
unset GMV_KILL_GRACE

# --- BEGIN tree helpers (von tests/test_symphony_host_scripts.py extrahiert) ---
# Prozessidentität = PID plus Startzeit aus /proc/<pid>/stat (Feld 22): Eine wiederverwendete
# PID hat eine andere Startzeit und wird nie signalisiert (Samira, Review #173, Auflage 2).
# Ausgabe: "<state> <starttime>"; Rückgabe 1, wenn der Prozess nicht (mehr) existiert.
proc_info() {
  local stat rest
  [[ "$1" =~ ^[0-9]+$ ]] || return 1
  { stat=$(<"/proc/$1/stat"); } 2>/dev/null || return 1
  rest="${stat##*) }"
  # shellcheck disable=SC2086
  set -- $rest
  [ "$#" -ge 20 ] || return 1
  echo "$1 ${20}"
}
# Eintrag "<pid>:<starttime>" lebt noch (gleiche Identität, kein Zombie).
entry_alive() {
  local pid=${1%%:*} start=${1#*:} info
  info=$(proc_info "$pid") || return 1
  [ "${info#* }" = "$start" ] && [ "${info%% *}" != "Z" ]
}
# PIDs des Laufbaums: CHILD, alle Nachkommen und alle Mitglieder der eigenen Prozessgruppe.
# Nie das Skript selbst.
run_tree_pids() {
  [ -n "$CHILD" ] || return 0
  ps -e -o pid=,ppid=,pgid= 2>/dev/null | awk -v root="$CHILD" -v pg="$PGID" -v me="$$" '
    { pid[NR] = $1; ppid[NR] = $2; pgid[NR] = $3; n = NR }
    END {
      mark[root] = 1; changed = 1
      while (changed) {
        changed = 0
        for (i = 1; i <= n; i++) {
          if (pid[i] in mark) continue
          if ((ppid[i] in mark) || (pg + 0 > 0 && pgid[i] == pg)) { mark[pid[i]] = 1; changed = 1 }
        }
      }
      for (p in mark) if (p != me) print p
    }'
}
# Gemerkte Einträge "<pid>:<starttime>": Nachkommen, die sich beim Beenden des Elternprozesses
# lösen (Waisen, eigene Sitzung), bleiben erreichbar. Jede Abfrage ergänzt neue Prozesse und
# entfernt beendete oder durch eine wiederverwendete PID ersetzte Einträge.
TREE_SNAP=""
refresh_snap() {
  local pid info e keep=""
  for pid in $(run_tree_pids); do
    info=$(proc_info "$pid") || continue
    [ "${info%% *}" != "Z" ] || continue
    e="$pid:${info#* }"
    case " $TREE_SNAP " in *" $e "*) ;; *) TREE_SNAP="$TREE_SNAP $e" ;; esac
  done
  for e in $TREE_SNAP; do
    entry_alive "$e" && keep="$keep $e"
  done
  TREE_SNAP="${keep# }"
}
run_tree_alive() {
  refresh_snap
  [ -n "$TREE_SNAP" ]
}
snap_alive_entries() {
  refresh_snap
  local e
  for e in $TREE_SNAP; do echo "$e"; done
}
# Signal an Einträge; die Identität wird unmittelbar vor dem kill erneut geprüft.
signal_entries() {  # Signal NAME, Einträge...
  local sig=$1 e
  shift
  for e in "$@"; do
    entry_alive "$e" || continue
    kill "-$sig" "${e%%:*}" 2>/dev/null || true
  done
}
# --- END tree helpers ---
# Ganzen Laufbaum beenden (Samira, Review #173, Auflage 1):
# 1. TERM an Gruppe und Nachkommen. Der Token-Helfer reicht es an den Wächter weiter, der
#    stoppt seinen Baum; danach widerruft der Helfer das Token.
# 2. Nach KILL_GRACE: KILL für den Kind-Baum, aber NICHT für den Token-Helfer (CHILD) und
#    nicht per Gruppen-KILL. Der Helfer beendet sich selbst, sobald sein Kind weg ist und das
#    Token widerrufen ist; darauf wartet der Wrapper höchstens REVOKE_GRACE Sekunden.
# 3. Erst danach KILL für den Helfer. Rückgabe 0 = nichts mehr übrig.
REVOKE_GRACE=75
kill_run_tree() {
  [ -n "$CHILD" ] || return 0
  run_tree_alive || { wait "$CHILD" 2>/dev/null || true; return 0; }
  TREE_KILLED=1
  echo "ALERT: Prozessbaum von Issue #$ISSUE wird beendet (TERM, nach ${KILL_GRACE}s KILL)" >&2
  # Schnappschuss VOR dem ersten Signal: danach sind Enkel evtl. schon Waisen.
  refresh_snap
  if [ "$GROUP_OK" = 1 ]; then kill -TERM -- "-$PGID" 2>/dev/null || true; fi
  mapfile -t ENTRIES < <(snap_alive_entries)
  signal_entries TERM "${ENTRIES[@]}"
  local end=$((SECONDS + KILL_GRACE)) e
  while run_tree_alive && [ "$SECONDS" -lt "$end" ]; do sleep 0.2; done
  if run_tree_alive; then
    end=$((SECONDS + REVOKE_GRACE))
    while run_tree_alive && [ "$SECONDS" -lt "$end" ]; do
      local others=()
      for e in $(snap_alive_entries); do [ "${e%%:*}" = "$CHILD" ] || others+=("$e"); done
      signal_entries KILL "${others[@]}"
      # Nur der Token-Helfer ist übrig: Widerruf läuft, nicht stören.
      sleep 0.2
    done
    mapfile -t ENTRIES < <(snap_alive_entries)
    signal_entries KILL "${ENTRIES[@]}"
    sleep 0.3
  fi
  wait "$CHILD" 2>/dev/null || true
  if run_tree_alive; then
    echo "ALERT: Prozessbaum von Issue #$ISSUE nicht vollständig beendet" >&2
    return 1
  fi
  return 0
}
release_slot() {
  local rc=$?
  trap '' TERM INT HUP  # Aufräumen nicht durch ein zweites Signal abbrechen lassen
  # Wrapper verlassen, solange Symphony noch irgendwo läuft (fehlendes Verdict, set -e,
  # Signal): zuerst den ganzen Baum beenden, dann bewerten.
  if [ -n "$CHILD" ]; then
    kill_run_tree || LEFTOVER=1
  fi
  # Unklarer Abbruch nach once-acquire (Proxy, Token, Signal, set -e): fail-closed.
  # Nur ohne bereits gesetztes Verdict: Ein früher entschiedener Ausgang (z. B. quota rc=9)
  # wird nicht zu rc=13 umgeschrieben (Samira, Review #173, Auflage 3).
  if [ "$ONCE_TAKEN" = 1 ] && [ "$VERDICT_DONE" = 0 ]; then
    VERDICT_DONE=1
    python3 "$GATE_PY" run-verdict --issue "$ISSUE" --rc 99 || rc=13
  fi
  if [ "$SLOT_HELD" = 1 ]; then
    python3 "$GATE_PY" slot-release --issue "$ISSUE" --pid "$$" || true
    SLOT_HELD=0
  fi
  exit "$rc"
}
on_signal() {
  local n=$1
  # Ignorieren statt zurücksetzen: Ein zweites Signal darf die EXIT-Trap (Baum beenden,
  # Verdict) nicht auslassen (Samira, Review #173, Auflage 3).
  trap '' TERM INT HUP
  echo "ALERT: Signal $n an den Wrapper (Issue #$ISSUE); Lauf wird abgebrochen" >&2
  exit $((128 + n))
}
trap release_slot EXIT
trap 'on_signal 15' TERM
trap 'on_signal 2' INT
trap 'on_signal 1' HUP
python3 "$GATE_PY" slot-acquire --issue "$ISSUE" --pid "$$" \
  --workflow "$PILOT_DIR/WORKFLOW.md" || exit $?
SLOT_HELD=1
# Eigener Lauf-Zustand je Issue (Samira, Bedingung 1): runs/issue-<n>/ mit eigener
# WORKFLOW.md (Label gmv-symphony-issue-<n>, workspace.root im Lauf-Verzeichnis),
# logs-root, Dashboard-Ausgabe und Wächter-Log. Exklusiv angelegt; existiert es: kein Start.
# VOR once-acquire (Samira, Review #149, Auflage 1): bekannte Start-Blockaden
# (run_dir_exists, unerwartete WORKFLOW-Struktur) beenden nur diesen Start mit rc=2,
# ohne Einmal-Sperre, ohne symphony-stop und ohne rc=13.
if ! RUN_DIR=$(python3 "$GATE_PY" prepare-run --issue "$ISSUE" --runs-dir "$PILOT_DIR/runs" \
  --workflow "$PILOT_DIR/WORKFLOW.md"); then
  echo "BLOCKED: Lauf-Verzeichnis für Issue #$ISSUE nicht angelegt; nur dieser Start endet" >&2
  exit 2
fi
if ! python3 "$GATE_PY" once-acquire --issue "$ISSUE" --dir "$ONCE_DIR"; then
  echo "BLOCKED: Issue #$ISSUE wurde bereits gestartet; kein zweiter Lauf" >&2
  exit 2
fi
ONCE_TAKEN=1
SYM_FLAGS=()
if [ "${GMV_SYMPHONY_GUARDRAIL_FLAG_APPROVED:-}" = "yes" ]; then
  SYM_FLAGS+=(--i-understand-that-this-will-be-running-without-the-usual-guardrails)
fi
unset GMV_SYMPHONY_GUARDRAIL_FLAG_APPROVED GMV_SYMPHONY_START_APPROVED
LOGROOT="$RUN_DIR/log"
RUN_OUT="$RUN_DIR/run.out"
WD_LOG="$RUN_DIR/watchdog.log"
# prepare-run legt $RUN_DIR/log an (logs-root), nicht $LOGROOT/log. Symphony schreibt
# disk_log nach $LOGROOT/log/symphony.log.N; der Wächter bekommt genau dieses
# Verzeichnis als --log. Vor #149/#154: mkdir -p "$LOGROOT/log". Ohne das Verzeichnis
# behandelt der Wächter den Pfad als Datei und bricht bei start_at_end ab (#145).
mkdir -p "$LOGROOT/log"
chmod 700 "$LOGROOT/log"
# Gemeinsamer Egress-Proxy: Start nur unter dem Slot-Lock (kein Start-/Stop-Race).
python3 "$GATE_PY" proxy-start --proxy-script "$HERE/egress-proxy.sh"
mapfile -d '' BW < <(gmv_bwrap_args)
# Einengung im Wrapper (bwrap-env.sh unverändert): Pilot-Verzeichnis nur lesbar,
# beschreibbar nur das eigene Lauf-Verzeichnis. Spätere Mounts überdecken frühere.
ISO=(--ro-bind "$PILOT_DIR" "$PILOT_DIR" --bind "$RUN_DIR" "$RUN_DIR")
set +e
setsid --wait python3 "$TOKEN_PY" exec -- \
  python3 "$WATCHDOG" --log "$LOGROOT/log" \
    --stdout-file "$RUN_OUT" \
    --budget 5000000 --reserve 300000 --max-sessions 3 --max-runtime 3600 -- \
  bwrap "${BW[@]}" "${ISO[@]}" --chdir "$RUN_DIR" -- \
  "$PILOT_DIR/symphony-nightly-linux_x86_64" "${SYM_FLAGS[@]}" --logs-root "$LOGROOT" \
  "$RUN_DIR/WORKFLOW.md" \
  2>>"$WD_LOG" &
CHILD=$!
# setsid führt direkt aus (das Skript-Kind ist kein Prozessgruppenführer): PGID == CHILD.
# Nur dann Gruppen-Signale benutzen; sonst fail-closed auf Nachkommen-Suche beschränken.
MY_PGID=$(ps -o pgid= -p "$$" 2>/dev/null | tr -d ' ')
for _ in $(seq 1 50); do
  CP=$(ps -o pgid= -p "$CHILD" 2>/dev/null | tr -d ' ')
  if [ -z "$CP" ] || [ "$CP" = "$CHILD" ]; then break; fi
  sleep 0.1
done
if [ "${CP:-}" = "$CHILD" ] && [ "$CHILD" != "$MY_PGID" ]; then
  PGID="$CHILD"
  GROUP_OK=1
fi
wait "$CHILD"; RC=$?
while kill -0 "$CHILD" 2>/dev/null; do wait "$CHILD"; RC=$?; done
# Nach dem Ende des Kindes darf nichts aus dem Baum übrig sein (fehlendes Verdict, Waisen).
if run_tree_alive; then
  echo "ALERT: nach dem Ende des Wächters laufen noch Prozesse; Baum wird beendet" >&2
  kill_run_tree || true
  LEFTOVER=1
fi
set -e
shopt -s nullglob
if ! python3 "$GATE_PY" quota-scan --issue "$ISSUE" "$RUN_OUT" "$WD_LOG" "$LOGROOT"/log/*; then
  VERDICT_DONE=1
  echo "ALERT: Quota/Auth fail-closed für Issue #$ISSUE (ALERTS.log); kein Retry" >&2
  exit 9
fi
VERDICT_DONE=1
if [ "$LEFTOVER" = 1 ]; then
  # Übrig gebliebene Prozesse sind ein unklarer Ausgang, auch wenn der Wächter ein Verdict schrieb.
  python3 "$GATE_PY" run-verdict --issue "$ISSUE" --rc 99 || true
  echo "ALERT: Prozessbaum von Issue #$ISSUE war nach dem Lauf nicht leer (ALERTS.log); weitere Starts gesperrt" >&2
  exit 13
fi
if ! python3 "$GATE_PY" run-verdict --issue "$ISSUE" --rc "$RC" --watchdog-log "$WD_LOG"; then
  echo "ALERT: unklarer Ausgang für Issue #$ISSUE (ALERTS.log); weitere Starts gesperrt" >&2
  exit 13
fi
exit "$RC"
