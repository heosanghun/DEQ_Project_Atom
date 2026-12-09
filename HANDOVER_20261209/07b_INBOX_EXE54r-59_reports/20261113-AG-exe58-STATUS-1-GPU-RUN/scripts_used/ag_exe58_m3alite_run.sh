#!/usr/bin/env bash
# ag_exe58_m3alite_run.sh - EXE-261113-58 (M3a-lite r2) Step 3 (Smoke) -> Step 4 (Main Run) on Server GPUs 5, 6, 7.
# Rules: UUID-targeted GPUs 5/6/7 only (NEVER 0, 2, 4, or HRM_repro), zero rm/kill/delete, strict SHA256 & smoke gate.
set -uo pipefail

export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
cd /home/shoon/cts_e1_s5 || exit 1

W=/home/shoon/cts_e1_s5/exe58_m3alite_20261113
SRC=$W/src
DEPS=$W/deps
SMOKE=$W/smoke
OUT=$W/out
LOGS=$W/logs

export PYTHONPATH="$SRC:/home/shoon/cts_e1_s5/scripts:$DEPS:${PYTHONPATH:-}"
PY=/home/shoon/system1_5/.venv/bin/python

U5=GPU-84d7eeb0-65e0-a5b1-d7db-d09ef59fe03a
U6=GPU-f99bbac4-fb7d-cc1f-3edd-3495951ff44c
U7=GPU-0eb58a21-c10d-3ad0-14c1-9e8b8b1ebf5b

MAIN_LOG=$LOGS/master_exe58.log
exec > >(tee -a "$MAIN_LOG") 2>&1

echo "=== EXE-58 M3a-lite r2 MASTER START $(date -Is) ==="
echo "launcher_sha256=$(sha256sum "$W/ag_exe58_m3alite_run.sh" | awk '{print $1}')"

# 1. Verify exact SHA256 of r2 scripts and canonical inputs before any GPU touch
check_sha() {
  local f=$1 exp=$2
  local act
  act=$(sha256sum "$f" | awk '{print $1}')
  echo "[SHA] $f -> $act"
  if [ "$act" != "$exp" ]; then
    echo "[FATAL] SHA256 mismatch on $f: expected $exp got $act"
    touch "$W/SHA_FAILED.flag"
    exit 1
  fi
}

check_sha "$SRC/cc_m3alite_train.py" "0920aebc58f1d1b4f9f4c5a4e391d09e9e930440580e9a363ba1d7929674d15b"
check_sha "$SRC/cc_m3alite_latents.py" "a217e84874c0254ce921228948381740eeff48691130ed1b51b20998dbce12b0"
check_sha "results_s7/cc_archive_20261027/enc21/enc31.pt" "576cb980a61fd711ea393fc0cf525230fcbcbc1d49843a46a0be1efee39e369d"
check_sha "configs/s7_train_993.json" "3088a153f1d7ffabf77423a9354cd97795b9dae2daa7f429255bacfd4293784c"
check_sha "results_s7/p6_item_order.json" "6c76ddb7cc4a1ee901291eee76ed99763ec5ebfec202cb30ba17f9bcee487e7c"
check_sha "data/stage2/math_train_prompts_5000.jsonl" "f2cf899a4e26ec3ba645b2b825ebd3c7249400c0aca399e3a50e7df976c921df"
check_sha "/home/shoon/checkpoints/m1_final_frozen.pt" "f2119bbe5c0ad914ee00c34e9109674d15de07c5e028e288ab05b88dd448d1f9"

# 2. Verify HRM_repro absence and idle status of GPUs 5, 6, 7
if ps -eo pid,user,cmd | grep -E 'HRM_repro' | grep -v grep; then
  echo "[INFO] HRM_repro process detected on host; checking GPU UUIDs..."
fi

for u in "$U5" "$U6" "$U7"; do
  m=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits -i "$u" | tr -d ' ')
  a=$(nvidia-smi --query-compute-apps=pid --format=csv,noheader -i "$u" | grep -c '^[0-9]' || true)
  echo "[GPU_CHECK] $u mem=${m}MiB apps=$a"
  if [ "$m" -ge 1024 ] || [ "$a" -ne 0 ]; then
    echo "[FATAL] GPU $u is not idle (mem=$m, apps=$a)"
    touch "$W/GPU_BUSY.flag"
    exit 1
  fi
done

# 3. Register in GPU_CLAIMS.md (append-only, never overwrite)
TS_CLAIM=$(date -Is)
{
  echo "| $TS_CLAIM | AG | EXE-261113-58 (M3a-lite r2) | GPU 5 ($U5) | L1 (K=4, aux=1.0, seed=2047) smoke+1500st+1593lat | tmux:s5_exe40 | ACTIVE |"
  echo "| $TS_CLAIM | AG | EXE-261113-58 (M3a-lite r2) | GPU 6 ($U6) | L0 (K=4, aux=0.0, seed=2047) smoke+1500st+1593lat | tmux:s5_exe40 | ACTIVE |"
  echo "| $TS_CLAIM | AG | EXE-261113-58 (M3a-lite r2) | GPU 7 ($U7) | L2 (K=1, aux=1.0, seed=2047) smoke+1500st+1593lat | tmux:s5_exe40 | ACTIVE |"
} | tee -a /home/shoon/cts_e1_s5/GPU_CLAIMS.md > "$LOGS/gpu_claims_added.txt"

# 4. Periodic 5-minute memory & GPU logger (stops cleanly via flag file without kill/rm)
(
  while [ ! -f "$W/MONITOR_STOP.flag" ]; do
    echo "=== MONITOR $(date -Is) ===" >> "$LOGS/mem_gpu_monitor.log"
    free -g >> "$LOGS/mem_gpu_monitor.log" 2>&1 || true
    nvidia-smi --query-gpu=index,uuid,memory.used,utilization.gpu --format=csv >> "$LOGS/mem_gpu_monitor.log" 2>&1 || true
    for _ in $(seq 1 30); do
      [ -f "$W/MONITOR_STOP.flag" ] && break
      sleep 10
    done
  done
) &

# 5. STEP 3: SMOKE (--max_items 8 --max_steps 5 + latents --max_items 5 for L1, L0, L2)
echo "=== STEP 3: SMOKE START $(date -Is) ==="
run_smoke() {
  local C=$1 GPU=$2
  local t_s
  t_s=$(date +%s)
  CUDA_VISIBLE_DEVICES=$GPU "$PY" "$SRC/cc_m3alite_train.py" \
    --condition "$C" --max_items 8 --max_steps 5 \
    --out_deq "$SMOKE/deq_smoke_${C}.pt" \
    --manifest "$SMOKE/manifest_smoke_${C}.json" > "$SMOKE/train_smoke_${C}.log" 2>&1
  local rc1=$?
  echo "[SMOKE-TRAIN-$C] rc=$rc1 elapsed=$(( $(date +%s) - t_s ))s $(date -Is)"
  if [ "$rc1" -ne 0 ]; then
    echo "$rc1" > "$SMOKE/rc_smoke_${C}"
    return 1
  fi
  CUDA_VISIBLE_DEVICES=$GPU "$PY" "$SRC/cc_m3alite_latents.py" \
    --deq_state "$SMOKE/deq_smoke_${C}.pt" \
    --out "$SMOKE/latents_smoke_${C}.pt" \
    --meta "$SMOKE/meta_smoke_${C}.json" \
    --max_items 5 > "$SMOKE/latents_smoke_${C}.log" 2>&1
  local rc2=$?
  echo "[SMOKE-LAT-$C] rc=$rc2 elapsed=$(( $(date +%s) - t_s ))s $(date -Is)"
  echo "$rc2" > "$SMOKE/rc_smoke_${C}"
  return "$rc2"
}

run_smoke L1 "$U5" &
p_s1=$!
run_smoke L0 "$U6" &
p_s0=$!
run_smoke L2 "$U7" &
p_s2=$!
wait "$p_s1"; rc_s1=$?
wait "$p_s0"; rc_s0=$?
wait "$p_s2"; rc_s2=$?

echo "[SMOKE-RCS] L1=$rc_s1 L0=$rc_s0 L2=$rc_s2"
if [ "$rc_s1" -ne 0 ] || [ "$rc_s0" -ne 0 ] || [ "$rc_s2" -ne 0 ]; then
  echo "[FATAL] Smoke process failed; aborting before Step 4"
  touch "$W/MONITOR_STOP.flag" "$W/SMOKE_FAILED.flag"
  exit 1
fi

"$PY" "$SRC/verify_smoke_gate.py" "$SMOKE" > "$SMOKE/verify_smoke_gate.log" 2>&1
rc_v=$?
cat "$SMOKE/verify_smoke_gate.log"
if [ "$rc_v" -ne 0 ]; then
  echo "[FATAL] Smoke verification gate failed (rc=$rc_v); aborting before Step 4"
  touch "$W/MONITOR_STOP.flag" "$W/SMOKE_FAILED.flag"
  exit 1
fi
touch "$W/SMOKE_OK.flag"
echo "=== STEP 3: SMOKE COMPLETE $(date -Is) ==="

# 6. STEP 4: MAIN RUN (L1 on U5, L0 on U6, L2 on U7: 1500 steps batch 4 seed 2047 -> 1593 items latents)
echo "=== STEP 4: MAIN RUN START $(date -Is) ==="
run_full() {
  local C=$1 GPU=$2
  local t0 t1 t2 rc_tr rc_lat
  t0=$(date +%s)
  echo "[FULL-TRAIN-$C] START $(date -Is) on $GPU"
  CUDA_VISIBLE_DEVICES=$GPU "$PY" "$SRC/cc_m3alite_train.py" \
    --condition "$C" \
    --out_deq "$OUT/deq_state_${C}.pt" \
    --manifest "$OUT/manifest_${C}.json" > "$LOGS/train_${C}.log" 2>&1
  rc_tr=$?
  t1=$(date +%s)
  echo "[FULL-TRAIN-$C] END rc=$rc_tr train_wall_s=$(( t1 - t0 )) $(date -Is)"
  if [ "$rc_tr" -ne 0 ] || [ ! -s "$OUT/deq_state_${C}.pt" ] || [ ! -s "$OUT/manifest_${C}.json" ]; then
    echo "{\"condition\":\"$C\",\"rc_train\":$rc_tr,\"rc_latents\":-1,\"train_wall_s\":$(( t1 - t0 )),\"latents_wall_s\":0}" > "$OUT/run_rc_${C}.json"
    return 1
  fi
  echo "[FULL-LAT-$C] START $(date -Is) on $GPU"
  CUDA_VISIBLE_DEVICES=$GPU "$PY" "$SRC/cc_m3alite_latents.py" \
    --deq_state "$OUT/deq_state_${C}.pt" \
    --out "$OUT/latents_${C}.pt" \
    --meta "$OUT/meta_${C}.json" > "$LOGS/latents_${C}.log" 2>&1
  rc_lat=$?
  t2=$(date +%s)
  echo "[FULL-LAT-$C] END rc=$rc_lat latents_wall_s=$(( t2 - t1 )) total_wall_s=$(( t2 - t0 )) $(date -Is)"
  echo "{\"condition\":\"$C\",\"rc_train\":$rc_tr,\"rc_latents\":$rc_lat,\"train_wall_s\":$(( t1 - t0 )),\"latents_wall_s\":$(( t2 - t1 )),\"total_wall_s\":$(( t2 - t0 ))}" > "$OUT/run_rc_${C}.json"
  return "$rc_lat"
}

run_full L1 "$U5" &
p_f1=$!
run_full L0 "$U6" &
p_f0=$!
run_full L2 "$U7" &
p_f2=$!
wait "$p_f1"; rc_f1=$?
wait "$p_f0"; rc_f0=$?
wait "$p_f2"; rc_f2=$?

echo "[FULL-RCS] L1=$rc_f1 L0=$rc_f0 L2=$rc_f2 $(date -Is)"

TS_REL=$(date -Is)
{
  echo "| $TS_REL | AG | EXE-261113-58 (M3a-lite r2) | GPU 5 ($U5) | L1 completed (rc=$rc_f1) | tmux:s5_exe40 | RELEASED |"
  echo "| $TS_REL | AG | EXE-261113-58 (M3a-lite r2) | GPU 6 ($U6) | L0 completed (rc=$rc_f0) | tmux:s5_exe40 | RELEASED |"
  echo "| $TS_REL | AG | EXE-261113-58 (M3a-lite r2) | GPU 7 ($U7) | L2 completed (rc=$rc_f2) | tmux:s5_exe40 | RELEASED |"
} | tee -a /home/shoon/cts_e1_s5/GPU_CLAIMS.md >> "$LOGS/gpu_claims_added.txt"

touch "$W/MONITOR_STOP.flag"

if [ "$rc_f1" -ne 0 ] || [ "$rc_f0" -ne 0 ] || [ "$rc_f2" -ne 0 ]; then
  echo "[FATAL] One or more full conditions failed: L1=$rc_f1 L0=$rc_f0 L2=$rc_f2"
  sha256sum "$OUT"/* "$LOGS"/* "$SMOKE"/* > "$OUT/SERVER_SHA256SUMS.txt" 2>/dev/null || true
  touch "$OUT/EXE58_FAILED.flag"
  exit 1
fi

sha256sum \
  "$OUT"/deq_state_L0.pt "$OUT"/manifest_L0.json "$OUT"/latents_L0.pt "$OUT"/meta_L0.json \
  "$OUT"/deq_state_L1.pt "$OUT"/manifest_L1.json "$OUT"/latents_L1.pt "$OUT"/meta_L1.json \
  "$OUT"/deq_state_L2.pt "$OUT"/manifest_L2.json "$OUT"/latents_L2.pt "$OUT"/meta_L2.json \
  "$SMOKE"/smoke_verification_summary.json \
  "$LOGS"/train_L0.log "$LOGS"/latents_L0.log \
  "$LOGS"/train_L1.log "$LOGS"/latents_L1.log \
  "$LOGS"/train_L2.log "$LOGS"/latents_L2.log \
  "$LOGS"/gpu_claims_added.txt > "$OUT/SERVER_SHA256SUMS.txt"

cat "$OUT/SERVER_SHA256SUMS.txt"
touch "$OUT/EXE58_ALL_DONE.flag"
echo "=== EXE-58 M3a-lite r2 MASTER COMPLETE $(date -Is) ==="
