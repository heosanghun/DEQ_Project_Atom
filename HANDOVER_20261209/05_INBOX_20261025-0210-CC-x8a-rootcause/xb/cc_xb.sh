#!/usr/bin/env bash
# CC 2026-10-29 PREREG-XB-20261029: bypass removal. Reader trained WITHOUT the problem text (g2v10 --text_drop 1.0, otherwise the
# X7A recipe), so the latent is the only route to the problem. Arms: XBZ47/XBZ49 = cached fixed-point z*' latents; XBO47 = oracle
# latents (positive control). Evaluation prompt-free: D2 (empty prefix, dev200/train200) for XB arms + references X7A47/X5O47
# (trained WITH prompt, evaluated prompt-free); then free generation prompt-free dev600 matched/shuffled for XBZ47 and XBO47.
# All outputs under /home (root fs nearly full). New paths only.
set -uo pipefail
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
cd /home/shoon/cts_e1_s5
ST=/tmp/cts_xb_stage; S=/tmp/cts_x_stage; D2=/tmp/cts_d2_stage; PY=/home/shoon/system1_5/.venv/bin/python
export PYTHONPATH=$S:/home/shoon/cts_e1_s5/scripts
W=/home/shoon/cts_e1_s5/results_s7/cc_archive_20261025/xb; O=results_s7/p6r/g2v9xb
TGT_TR=results_s7/p6r/g2v9x5base/gen_Ctrain.jsonl; TGT_DEV=results_s7/p6r/g2v6s1/gen_C.jsonl
ZA_TR=results_s7/g2v2/zstar_zsrcinj_train1000.pt; ZA_DEV=results_s7/g2v2/zstar_zsrcinj_dev600.pt; ORA=/tmp/cts_s2/oracle_latents.pt
U5=GPU-84d7eeb0-65e0-a5b1-d7db-d09ef59fe03a; U6=GPU-f99bbac4-fb7d-cc1f-3edd-3495951ff44c; U7=GPU-0eb58a21-c10d-3ad0-14c1-9e8b8b1ebf5b
echo "=== XB start $(date '+%F %T') launcher_sha $(sha256sum "$0" | cut -d' ' -f1) ==="; df -B1 --output=target,avail / /home | tail -n 2
(cd $ST && sha256sum -c SHA256SUMS.txt) || { echo "[FATAL] stage SHA"; exit 1; }
sha256sum $S/g2v10_train.py $S/g2v9_xattn.py $S/make_s0spec_x.py $D2/d2_helpers.py $TGT_TR $TGT_DEV $ZA_TR $ZA_DEV $ORA /tmp/cts_x7/bridge_X7A47.pt /tmp/cts_x5/bridge_X5O47.pt
for f in $W $O; do [ -e $f ] && { echo "[FATAL] exists $f"; exit 1; }; done; mkdir -m 700 $W; mkdir -p $O
for u in $U5 $U6 $U7; do m=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits -i $u | tr -d ' '); a=$(nvidia-smi --query-compute-apps=pid --format=csv,noheader -i $u | grep -c '^[0-9]' || true)
  echo "[CHECK] $u mem=$m apps=$a"; [ "$m" -lt 1024 ] && [ "$a" -eq 0 ] || { echo "[FATAL] busy $u"; exit 1; }; done
# ---- training (X7A recipe + --text_drop 1.0)
TR() { # tag zfile seed gpu
  CUDA_VISIBLE_DEVICES=$4 $PY -B $S/g2v10_train.py --zfile $2 --targets $TGT_TR --seed $3 --max_steps 1500 --text_drop 1.0 \
    --out $W/bridge_$1.pt --manifest $W/manifest_$1.json > $W/train_$1.log 2>&1; local rc=$?
  echo "[TR-$1] rc=$rc $(date '+%T') $(grep -h 'Step' $W/train_$1.log | tail -n 1 | cut -c1-150)"; echo $rc > $W/rc_$1
}
TR XBZ47 $ZA_TR 2047 $U5 & TR XBZ49 $ZA_TR 2049 $U6 & TR XBO47 $ORA 2047 $U7 & wait
for T in XBZ47 XBZ49 XBO47; do [ "$(cat $W/rc_$T)" = 0 ] && [ -s $W/bridge_$T.pt ] || { echo "[FATAL] training $T"; tail -n 20 $W/train_$T.log | cut -c1-240; exit 1; }
  $PY -c "import json,sys;m=json.load(open(sys.argv[1]));print('[MANIFEST-$T] text_drop',m['text_drop'],'n_text_dropped',m['n_text_dropped'],'visits',m['n_sample_visits'],'ans_ce_last200',round(m['final_ans_ce_last200'],4))" $W/manifest_$T.json; done
# ---- D2 prompt-free, empty prefix
d2() { # gpu tag ckpt split lat tgt
  local o=$W/d2np_${2}_${4}200; CUDA_VISIBLE_DEVICES=$1 $PY -B $ST/d2_np.py --source_root /home/shoon/cts_e1_s5 --stage_dir $S --split $4 --prefix_mode empty --prompt_mode empty \
    --max_items 200 --checkpoint $3 --latents $5 --targets $6 --out $o.jsonl > $o.log 2>&1; echo "[D2NP-$2-$4] rc=$? $(date '+%T') $(tail -n 1 $o.log | cut -c1-120)"
}
( d2 $U5 XBZ47 $W/bridge_XBZ47.pt dev $ZA_DEV $TGT_DEV; d2 $U5 XBZ47 $W/bridge_XBZ47.pt train $ZA_TR $TGT_TR; d2 $U5 X7A47 /tmp/cts_x7/bridge_X7A47.pt dev $ZA_DEV $TGT_DEV; d2 $U5 X7A47 /tmp/cts_x7/bridge_X7A47.pt train $ZA_TR $TGT_TR ) &
( d2 $U6 XBZ49 $W/bridge_XBZ49.pt dev $ZA_DEV $TGT_DEV; d2 $U6 XBZ49 $W/bridge_XBZ49.pt train $ZA_TR $TGT_TR ) &
( d2 $U7 XBO47 $W/bridge_XBO47.pt dev $ORA $TGT_DEV; d2 $U7 XBO47 $W/bridge_XBO47.pt train $ORA $TGT_TR; d2 $U7 X5O47 /tmp/cts_x5/bridge_X5O47.pt dev $ORA $TGT_DEV; d2 $U7 X5O47 /tmp/cts_x5/bridge_X5O47.pt train $ORA $TGT_TR ) &
wait
for f in $W/d2np_*.summary.json; do $PY -c "import json,sys,os;s=json.load(open(sys.argv[1]));p=s['paired'];print('[D2NP-SUM]',os.path.basename(sys.argv[1]),'prompt',s.get('prompt_mode'),'n',s['n'],'M-S',round(p['matched-minus-shuffled']['mean_nats'],4),[round(x,4) for x in p['matched-minus-shuffled']['ci95_nats']],'M-N',round(p['matched-minus-none']['mean_nats'],4))" $f; done
touch $W/XB_D2_DONE.flag
# ---- secondary: free generation prompt-free (dev600)
G() { # tag ckpt lat cond gpu
  local f=$O/$([ $4 = matched ] && echo gen || echo genB1)_$1.jsonl
  CUDA_VISIBLE_DEVICES=$5 $PY -B $ST/g2v9_gen_np.py --ckpt $2 --zfile $3 --cond $4 --prompt_mode empty --out $f > $W/gen_$1_$4.log 2>&1; echo "[GEN-$1-$4] rc=$? rows=$(wc -l < $f) $(date '+%T')"
}
( G XBZ47 $W/bridge_XBZ47.pt $ZA_DEV matched $U5; G XBZ47 $W/bridge_XBZ47.pt $ZA_DEV shuffled $U5 ) &
( G XBO47 $W/bridge_XBO47.pt $ORA matched $U6; G XBO47 $W/bridge_XBO47.pt $ORA shuffled $U6 ) &
( G XBZ49 $W/bridge_XBZ49.pt $ZA_DEV matched $U7; G XBZ49 $W/bridge_XBZ49.pt $ZA_DEV shuffled $U7 ) &
wait
$PY $S/make_s0spec_x.py $W/s0spec.json $O XBZ47,XBZ49,XBO47
nice -n 19 bash -c "ulimit -v 62914560; $PY scripts/g2v5_s0_grade.py $W/s0spec.json $W/xb_items.json" > $W/grade.log 2>&1; echo "[GRADE] rc=$?"; grep "S0" $W/grade.log
sha256sum $ST/*.py $W/bridge_*.pt $W/manifest_*.json $W/d2np_*.jsonl $W/d2np_*.summary.json $O/*.jsonl $W/xb_items.json 2>/dev/null
df -B1 --output=target,avail / /home | tail -n 2; touch $W/XB_DONE.flag; echo "=== XB end $(date '+%F %T') ==="
