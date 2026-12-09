#!/usr/bin/env bash
# CC 2026-10-25: removes ONLY CC-created, regenerable intermediates whose results+SHA are already published on GitHub
# (INBOX/20261025-0210-CC-x8a-rootcause). Default = dry run (lists, checks, sizes). Pass --apply to delete.
# Safety checks per path: exists, regular file or CC dir, owned by shoon, not open by any process (fuser), not under checkpoints/.
set -uo pipefail
APPLY=0; [ "${1:-}" = "--apply" ] && APPLY=1
FILES=(
  /tmp/cts_d2_full/lat_train_X8A47.pt          # D2 train latents (X8A47), D2 done 08:48; regenerable from /tmp/cts_x8a/deq_X8A47.pt
  /tmp/cts_d2_full/lat_train_X8B47.pt          # D2 train latents (X8B47); regenerable from /tmp/cts_x8b/deq_X8B47.pt
  /tmp/cts_x8d/latdev_X8D49.pt                 # X8D49 dev latents; gens graded, SHA 2a041c60... recorded; regenerable from deq_X8D49.pt
  /tmp/cts_x8d/latdev_X8D50.pt                 # X8D50 dev latents; SHA 674b4fb4... recorded; regenerable from deq_X8D50.pt
  /home/shoon/cts_e1_s5/results_s7/cc_archive_20261025/x8ds_smoke/legacy/bridge.pt             # copy of frozen X5O47 reader (verified identical)
  /home/shoon/cts_e1_s5/results_s7/cc_archive_20261025/x8ds_smoke/undamped_previous/bridge.pt  # same
  /home/shoon/cts_e1_s5/results_s7/cc_archive_20261025/x8ds_smoke/lat_train16_initial.pt       # 16-item smoke latents; residual JSON kept
  /home/shoon/cts_e1_s5/results_s7/cc_archive_20261025/x8ds_smoke/lat_train16_legacy.pt
  /home/shoon/cts_e1_s5/results_s7/cc_archive_20261025/x8ds_smoke/lat_train16_undamped_previous.pt
)
DIRS=(
  /tmp/cts_x8b_smoke    # CC smoke 5-step X8-B (logs/manifest on GitHub)
  /tmp/cts_x8c_smoke    # CC smoke X8-C
  /tmp/cts_x8d_smoke    # CC smoke X8-D (verify_smoke.json on GitHub)
)
total=0; ok=1
chk() { local p=$1; [ -e "$p" ] || { echo "SKIP missing  $p"; return 1; }; [ "$(stat -c %U "$p")" = shoon ] || { echo "SKIP owner    $p"; return 1; }
  case "$p" in */checkpoints/*|*decoder_l0*|*decoder_l1*|*zstar_s5_400*|*s5_eval_grader*) echo "SKIP protected $p"; return 1;; esac
  if fuser -s "$p" 2>/dev/null; then echo "SKIP in-use   $p"; return 1; fi; return 0; }
for f in "${FILES[@]}"; do chk "$f" || continue; [ -f "$f" ] || { echo "SKIP not-file $f"; continue; }
  s=$(stat -c %s "$f"); total=$((total+s)); echo "DEL  $(numfmt --to=iec $s)  $(sha256sum "$f" | cut -c1-16)…  $f"; [ $APPLY -eq 1 ] && rm -f -- "$f"; done
for d in "${DIRS[@]}"; do chk "$d" || continue; [ -d "$d" ] || { echo "SKIP not-dir  $d"; continue; }
  if [ -n "$(find "$d" -type f -exec fuser -s {} \; -print 2>/dev/null | head -1)" ]; then echo "SKIP in-use   $d"; continue; fi
  s=$(du -sb "$d" | cut -f1); total=$((total+s)); echo "DEL  $(numfmt --to=iec $s)  dir  $d ($(find "$d" -type f | wc -l) files)"; [ $APPLY -eq 1 ] && rm -rf -- "$d"; done
echo "TOTAL $(numfmt --to=iec $total) ($total bytes)  apply=$APPLY"; df -h / /home | sed -n 2,3p
