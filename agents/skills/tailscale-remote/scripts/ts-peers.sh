#!/usr/bin/env bash
# Probe online Tailscale peers in parallel and report CPU, RAM, and battery headroom.
set -euo pipefail

MAX_LOAD_PCT=60
MIN_FREE_MEM_PCT=20
MIN_FREE_MEM_MB=1024
CONNECT_TIMEOUT=3

WANT_OS=""
ALLOW_BATTERY=0
INCLUDE_OFFLINE=0
PICK=0

usage() {
  cat <<'EOF'
Usage: ts-peers.sh [options]

  --os linux|darwin   filter by target OS (macos accepted as darwin)
  --allow-battery     treat peers on battery as ready
  --include-offline   show offline peers in table output
  --pick              print the best ready peer target and exit 0 (exit 2 if none)
  -h, --help          show this help
EOF
}

die() {
  echo "ts-peers: $*" >&2
  exit 1
}

while [ $# -gt 0 ]; do
  case "$1" in
    --os)
      [ $# -ge 2 ] || die "--os needs a value"
      WANT_OS="$(printf '%s' "$2" | tr '[:upper:]' '[:lower:]')"
      [ "$WANT_OS" = "macos" ] || [ "$WANT_OS" = "osx" ] && WANT_OS="darwin"
      shift 2
      ;;
    --allow-battery) ALLOW_BATTERY=1; shift ;;
    --include-offline) INCLUDE_OFFLINE=1; shift ;;
    --pick) PICK=1; shift ;;
    -h | --help) usage; exit 0 ;;
    *) die "unknown option: $1" ;;
  esac
done

command -v tailscale >/dev/null 2>&1 || die "tailscale not found in PATH"
command -v jq >/dev/null 2>&1 || die "jq not found in PATH"

# shellcheck disable=SC2016
REMOTE_PROBE='
os=$(uname -s | tr "[:upper:]" "[:lower:]")
arch=$(uname -m)
if [ "$os" = "darwin" ]; then
  cores=$(sysctl -n hw.ncpu 2>/dev/null || echo 1)
  load1=$(sysctl -n vm.loadavg 2>/dev/null | awk "{print \$2}")
  mem_total=$(sysctl -n hw.memsize 2>/dev/null | awk "{printf \"%d\", \$1/1048576}")
  psize=$(pagesize 2>/dev/null || echo 16384)
  mem_avail=$(vm_stat 2>/dev/null | awk -v ps="$psize" "/Pages free:|Pages inactive:|Pages speculative:|Pages purgeable:/ { gsub(/\./, \"\", \$NF); s+=\$NF } END { printf \"%d\", (s*ps)/1048576 }")
  batt=$(pmset -g batt 2>/dev/null || true)
  case "$batt" in *"Battery Power"*) on_batt=1 ;; *"AC Power"*) on_batt=0 ;; *) on_batt=-1 ;; esac
  batt_pct=$(printf "%s\n" "$batt" | awk -F"[;%]" "/[0-9]+%/ { gsub(/[^0-9]/, \"\", \$1); print \$1; exit }")
else
  cores=$(nproc 2>/dev/null || echo 1)
  load1=$(awk "{print \$1}" /proc/loadavg 2>/dev/null || echo 0)
  mem_total=$(awk "/^MemTotal:/ {printf \"%d\", \$2/1024}" /proc/meminfo 2>/dev/null || echo 0)
  mem_avail=$(awk "/^MemAvailable:/ {printf \"%d\", \$2/1024}" /proc/meminfo 2>/dev/null || echo 0)
  on_batt=-1; batt_pct=""
  for p in /sys/class/power_supply/*; do
    [ -r "$p/type" ] && [ "$(cat "$p/type" 2>/dev/null || true)" = "Battery" ] || continue
    [ -r "$p/scope" ] && [ "$(cat "$p/scope" 2>/dev/null || true)" = "Device" ] && continue
    [ -r "$p/capacity" ] && [ -z "$batt_pct" ] && batt_pct=$(cat "$p/capacity" 2>/dev/null || true)
    st=$(cat "$p/status" 2>/dev/null || true)
    [ "$st" = "Discharging" ] && on_batt=1
    [ -n "$st" ] && [ "$st" != "Discharging" ] && [ "$on_batt" != "1" ] && on_batt=0
  done
fi
printf "%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n" "$os" "$arch" "$cores" "$load1" "$mem_total" "$mem_avail" "$on_batt" "$batt_pct"
'

status_json="$(tailscale status --json)"
tmp_dir="$(mktemp -d)"
trap 'rm -rf "$tmp_dir"' EXIT

probe_one() {
  local idx="$1" name="$2" target="$3" ts_os="$4" online="$5" net="$6"
  local out_file="$tmp_dir/${idx}.tsv"

  if [ "$online" != "true" ]; then
    printf '9\t0\t%s\t%s\t%s\t%s\t-\t-\t-\t-\tskip: offline\n' \
      "$name" "$target" "$ts_os" "$net" >"$out_file"
    return
  fi

  local raw err_file err
  err_file="$tmp_dir/${idx}.err"
  if ! raw="$(ssh -o BatchMode=yes -o ConnectTimeout="$CONNECT_TIMEOUT" \
    -o StrictHostKeyChecking=accept-new "$target" sh -s <<<"$REMOTE_PROBE" 2>"$err_file")"; then
    err="$(awk 'NF { line=$0 } END { print line }' "$err_file" | tr '\t' ' ' | tr -d '\r')"
    [ -n "$err" ] || err="ssh unreachable"
    printf '9\t0\t%s\t%s\t%s\t%s\t-\t-\t-\t-\tskip: %s\n' \
      "$name" "$target" "$ts_os" "$net" "$err" >"$out_file"
    return
  fi

  local os arch cores load1 mem_total mem_avail on_batt batt_pct
  IFS=$'\t' read -r os arch cores load1 mem_total mem_avail on_batt batt_pct <<<"$raw"
  [ "${cores:-0}" -ge 1 ] 2>/dev/null || cores=1

  local load_pct mem_pct score
  load_pct="$(LC_ALL=C awk -v l="${load1:-0}" -v c="$cores" 'BEGIN { printf "%d", (l/c)*100 }')"
  mem_pct="$(LC_ALL=C awk -v a="${mem_avail:-0}" -v t="${mem_total:-0}" 'BEGIN { printf "%d", (t>0) ? (a/t)*100 : 0 }')"
  score="$(LC_ALL=C awk -v c="$cores" -v lp="$load_pct" -v a="${mem_avail:-0}" -v net="$net" -v b="${on_batt:--1}" '
    BEGIN {
      fc = c * (1.0 - (lp > 100 ? 100 : lp) / 100.0)
      mgb = a / 1024.0; if (mgb > 64) mgb = 64
      s = fc * 10 + mgb * 1.5 + (net == "direct" ? 5 : 0) + (b == 1 ? -10 : 2)
      printf "%d", s * 10
    }')"

  local power="AC"
  if [ "$on_batt" = "1" ]; then
    power="BATT${batt_pct:+ ${batt_pct}%}"
  elif [ "$on_batt" = "0" ] && [ -n "$batt_pct" ]; then
    power="AC ${batt_pct}%"
  fi

  local reasons=()
  [ -n "$WANT_OS" ] && [ "$os" != "$WANT_OS" ] && reasons+=("os=$os")
  [ "$load_pct" -gt "$MAX_LOAD_PCT" ] && reasons+=("load=${load_pct}%")
  if [ "${mem_total:-0}" -gt 0 ]; then
    [ "$mem_pct" -lt "$MIN_FREE_MEM_PCT" ] && reasons+=("free_ram=${mem_pct}%")
    [ "${mem_avail:-0}" -lt "$MIN_FREE_MEM_MB" ] && reasons+=("free_ram=${mem_avail}MB")
  fi
  [ "$on_batt" = "1" ] && [ "$ALLOW_BATTERY" -eq 0 ] && reasons+=("on_battery")

  local rank=0 status="ready"
  if [ "${#reasons[@]}" -gt 0 ]; then
    rank=1
    status="skip: $(IFS=','; echo "${reasons[*]}")"
  fi

  printf '%d\t%d\t%s\t%s\t%s/%s\t%s\t%s\t%s (%s%%)\t%s/%sMB (%s%%)\t%s\t%s\n' \
    "$rank" "$score" "$name" "$target" "$os" "$arch" "$net" "$cores" \
    "$load1" "$load_pct" "$mem_avail" "$mem_total" "$mem_pct" "$power" "$status" >"$out_file"
}

idx=0
while IFS=$'\t' read -r name target ts_os online net; do
  [ -n "$name" ] || continue
  [ "$online" != "true" ] && [ "$INCLUDE_OFFLINE" -eq 0 ] && [ "$PICK" -eq 0 ] && continue
  idx=$((idx + 1))
  probe_one "$idx" "$name" "$target" "$ts_os" "$online" "$net" &
done < <(
  jq -r '
    (.Peer // {}) | to_entries[] | .value |
    ((.DNSName // "") | sub("\\.$"; "")) as $dns |
    (if $dns != "" then ($dns | split(".")[0]) else (.HostName // "") end) as $name |
    ((.TailscaleIPs // []) | map(select(contains(":") | not)) | .[0] // ((.TailscaleIPs // [])[0] // "")) as $ip |
    (if $dns != "" then $dns else $ip end) as $target |
    ((.OS // "") | ascii_downcase | if . == "macos" then "darwin" else . end) as $os |
    (if (.CurAddr // "") != "" then "direct" elif (.Relay // "") != "" then ("relay:" + .Relay) else "-" end) as $net |
    [$name, $target, $os, ((.Online // false) | tostring), $net] | @tsv
  ' <<<"$status_json"
)
wait

shopt -s nullglob
files=("$tmp_dir"/*.tsv)
if [ "${#files[@]}" -eq 0 ]; then
  [ "$PICK" -eq 1 ] && { echo "ts-peers: no online Tailscale peers" >&2; exit 2; }
  echo "No online Tailscale peers found."
  exit 0
fi

sorted="$(sort -t$'\t' -k1,1n -k2,2nr -k3,3 "${files[@]}")"

if [ "$PICK" -eq 1 ]; then
  best="$(awk -F'\t' '$1 == 0 { print $4; exit }' <<<"$sorted")"
  if [ -n "$best" ]; then
    echo "$best"
    exit 0
  fi
  summary="$(awk -F'\t' '{ printf "%s%s (%s)", (NR>1 ? "; " : ""), $3, $11 }' <<<"$sorted")"
  echo "ts-peers: no ready peer ($summary)" >&2
  exit 2
fi

{
  printf 'HOST\tOS/ARCH\tNET\tCORES\tLOAD\tFREE RAM\tPOWER\tSTATUS\n'
  awk -F'\t' '{ printf "%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n", $3, $5, $6, $7, $8, $9, $10, $11 }' <<<"$sorted"
} | column -t -s $'\t'
