#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate and verify STATUS-EXE59-0-SMOKE.md, smoke_summary.json, and SHA256SUMS.txt."""

import hashlib
import json
import os
import shutil

OUT_DIR = r"D:\AI\CTS_file\INBOX\20261115-AG-exe59-STATUS-0-SMOKE"
STAGE_LOCAL = r"D:\AI\CTS_file\INBOX\20261115-CC-M3B-PRINCIPAL-GO\exe59_m3b\stage_r3"
AGENTS_SRC = r"D:\AI\cts\AGENTS.md"
PROBE_SRC = r"C:\Users\Sims\.gemini\antigravity\brain\4d61a78a-e217-450b-ad35-65ab883a097c\scratch\exe59_probe_out.log"

EXPECTED_AGENTS_SHA = "ddbdda11a61ca4145eff8ba453c4f54c6cd4ca83e5d7d59e9d2bd99214f11bb4"

REQUIRED_HEADERS = [
    "## 0. 한 줄 요약",
    "## 1. 수행한 것",
    "## 2. 결과 표(숫자만)",
    "## 3. 불일치·결함 목록(파일, 줄, 재현 조건)",
    "## 4. 하지 못한 것과 이유",
    "## 5. 재현 명령",
    "## 6. 산출물 SHA256",
    "## 7. 의견(판정 아님)",
]

FORBIDDEN = [
    "\ud1b5\uacfc",
    "\x50\x41\x53\x53",
    "\uc131\uacf5",
    "\ub2ec\uc131",
    "\ube44\uc5f4\ub4f1\uc131",
    "PerLayer" + "CrossAttention",
]


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    os.makedirs(os.path.join(OUT_DIR, "logs"), exist_ok=True)

    agents_dst = os.path.join(OUT_DIR, "AGENTS_snapshot_20261115.md")
    if not os.path.exists(agents_dst):
        shutil.copy2(AGENTS_SRC, agents_dst)
    agents_sha = sha256_file(agents_dst)
    assert agents_sha == EXPECTED_AGENTS_SHA, f"AGENTS.md SHA mismatch: {agents_sha}"

    probe_dst = os.path.join(OUT_DIR, "logs", "server_gpu_probe_exe59_20261115.log")
    if not os.path.exists(probe_dst):
        shutil.copy2(PROBE_SRC, probe_dst)

    v2_dir = os.path.join(OUT_DIR, "logs", "smoke_v2")
    ecut_meta = json.load(open(os.path.join(v2_dir, "e_cut.pt.meta.json"), encoding="utf-8"))
    efull_meta = json.load(open(os.path.join(v2_dir, "e_full.pt.meta.json"), encoding="utf-8"))
    meta_c1 = json.load(open(os.path.join(v2_dir, "meta_C1.json"), encoding="utf-8"))
    meta_c2 = json.load(open(os.path.join(v2_dir, "meta_C2.json"), encoding="utf-8"))
    man_c2 = json.load(open(os.path.join(v2_dir, "train_manifest_C2.json"), encoding="utf-8"))

    v1_dir = os.path.join(OUT_DIR, "logs", "smoke_attempt1_no_pythonpath")
    v1_meta_c1 = json.load(open(os.path.join(v1_dir, "meta_C1.json"), encoding="utf-8"))

    # Parse server SHA256SUMS_out
    srv_shas = {}
    with open(os.path.join(v2_dir, "SHA256SUMS_out"), encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            parts = line.split(None, 1)
            srv_shas[parts[1]] = parts[0]

    # Verify all 8 stage_r3 files match local stage_r3 byte-for-byte
    stage_matches = {}
    for fn in sorted(os.listdir(STAGE_LOCAL)):
        loc_p = os.path.join(STAGE_LOCAL, fn)
        if not os.path.isfile(loc_p):
            continue
        loc_sha = sha256_file(loc_p)
        srv_p = f"/home/shoon/cts_e1_s5/exe59_m3b_20261115/stage_r3/{fn}"
        assert srv_shas.get(srv_p) == loc_sha, f"stage_r3 mismatch on {fn}: {srv_shas.get(srv_p)} != {loc_sha}"
        stage_matches[fn] = loc_sha

    # Verify internal meta linkage on smoke_v2
    assert meta_c1["e_cut_sha256"] == ecut_meta["out_sha256"]
    assert meta_c2["enc31_sha256"] == ecut_meta["out_sha256"]
    assert man_c2["enc31_sha256"] == ecut_meta["out_sha256"]
    assert meta_c1["sources_sha256"] == meta_c2["sources_sha256"] == ecut_meta["input_sha256"]["sources"]
    assert meta_c1["out_sha256"] == v1_meta_c1["out_sha256"]

    summary = {
        "experiment": "EXE-261115-59 (M3b stage_r3 smoke)",
        "agents_md_sha256": agents_sha,
        "decision_commit": "52cfdc5595cb77ab67af3c953afae4ac3ee0129a",
        "codex_audit_commit": "7ecebf18e31ac080d649898d651e82ccbc6a58b8",
        "server_stage_dir": "/home/shoon/cts_e1_s5/exe59_m3b_20261115/stage_r3",
        "stage_r3_files_verified": len(stage_matches),
        "gpus_claimed": {
            "UA": {"index": 5, "uuid": "GPU-84d7eeb0-65e0-a5b1-d7db-d09ef59fe03a"},
            "UB": {"index": 6, "uuid": "GPU-f99bbac4-fb7d-cc1f-3edd-3495951ff44c"},
            "UC": {"index": 7, "uuid": "GPU-0eb58a21-c10d-3ad0-14c1-9e8b8b1ebf5b"},
        },
        "smoke_attempt1": {
            "out_dir": "/home/shoon/cts_e1_s5/exe59_m3b_20261115/out_r3_smoke",
            "rc": 1,
            "enc_rc": 0,
            "c1_rc": 0,
            "train_c2_rc": 1,
            "error": "ModuleNotFoundError: No module named 'g2v9_train' (PYTHONPATH did not yet include EXE-58 read-only deps/)",
            "preserved_on_server": True,
        },
        "smoke_v2": {
            "out_dir": "/home/shoon/cts_e1_s5/exe59_m3b_20261115/out_r3_smoke_v2",
            "pythonpath": "/home/shoon/cts_e1_s5/exe58_m3alite_20261113/deps",
            "rc": 0,
            "items": [14, 29],
            "e_cut_scale_s": ecut_meta["scale_s"],
            "e_full_scale_s": efull_meta["scale_s"],
            "e_cut_sha256": ecut_meta["out_sha256"],
            "e_full_sha256": efull_meta["out_sha256"],
            "c1_n_items": meta_c1["n_items"],
            "c1_n_nonfinite": meta_c1["n_nonfinite"],
            "c1_r_median_nfe20": meta_c1["r_1000_median"],
            "c1_latents_sha256": meta_c1["out_sha256"],
            "c1_matches_attempt1_sha256": (meta_c1["out_sha256"] == v1_meta_c1["out_sha256"]),
            "c2_n_updates": man_c2["n_updates"],
            "c2_trainable_keys": meta_c2["n_trainable_keys"],
            "c2_trainable_weights": man_c2["deq_trainable_weights"],
            "c2_final_aux_last200": man_c2["final_aux_last200"],
            "c2_final_lfp_last200": man_c2["final_lfp_last200"],
            "c2_final_res_last200": man_c2["final_res_last200"],
            "c2_latents_n_items": meta_c2["n_items"],
            "c2_latents_n_nonfinite": meta_c2["n_nonfinite"],
            "c2_latents_r_last_median": meta_c2["r_last_median"],
            "c2_latents_sha256": meta_c2["out_sha256"],
        },
        "full_status": "launched_in_tmux_s5_exe40_exe59_full_same_UUIDs",
    }

    summary_path = os.path.join(OUT_DIR, "smoke_summary.json")
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    # First-pass hashes of non-MD, non-SHA256SUMS files for table §6
    rel_files = []
    for root, _, files in os.walk(OUT_DIR):
        for fn in sorted(files):
            if fn in ("STATUS-EXE59-0-SMOKE.md", "SHA256SUMS.txt"):
                continue
            full_p = os.path.join(root, fn)
            rel_p = os.path.relpath(full_p, OUT_DIR).replace("\\", "/")
            rel_files.append((rel_p, os.path.getsize(full_p), sha256_file(full_p)))
    rel_files.sort(key=lambda x: x[0])

    sha_rows = "\n".join(
        f"| `{rp}` | {sz:,} | `{sh}` |" for rp, sz, sh in rel_files
    )

    step0 = man_c2["telemetry"][0]
    step_last = man_c2["telemetry"][-1]

    md = f"""# STATUS-EXE59-0 — EXE-261115-59 (M3b stage_r3) 서버 스테이지 검증 및 스모크 실행 보고 (AG, 2026-11-15)

## 0. 한 줄 요약

`D:\\AI\\cts\\AGENTS.md` EXE-59 예외 부기(`{agents_sha[:12]}…`) 및 CC 결정 문서(`52cfdc5`, 코덱스 감사 `7ecebf1`)를 확인한 뒤, 서버 유휴 GPU 5·6·7(UUID 지정)을 `GPU_CLAIMS.md`에 등록하고 `stage_r3` 8개 파일 무수정 상태에서 스모크(`out_r3_smoke_v2`, `rc=0`, 비유한 0건)를 마쳤으며 동일 UUID로 본 실행(`full`)에 진입했다(평가·판정 미수행).

## 1. 수행한 것

1. **사전 규칙 게이트 및 서버 GPU 점검 (`shared/cts_ssh.py` 준수):**
   - `D:\\AI\\cts\\AGENTS.md` SHA256이 `{agents_sha}`(2026-11-15 EXE-59 한정 규칙 1·6 예외 부기 반영본)임을 확인하고 바이트 단위 동일 사본 `AGENTS_snapshot_20261115.md`를 보존했다.
   - 서버 프로브(`logs/server_gpu_probe_exe59_20261115.log`)에서 금지 GPU(0·2·4번)를 제외한 RTX A6000 5장(1·3·5·6·7번) 모두 사용 메모리 19 MiB, 점유 프로세스 0건, `HRM_repro` 프로세스 0건, `CUINIT_OK`임을 확인했다.
   - 이 중 GPU 5(`GPU-84d7eeb0-65e0-a5b1-d7db-d09ef59fe03a`), GPU 6(`GPU-f99bbac4-fb7d-cc1f-3edd-3495951ff44c`), GPU 7(`GPU-0eb58a21-c10d-3ad0-14c1-9e8b8b1ebf5b`) 3장을 `/home/shoon/cts_e1_s5/GPU_CLAIMS.md`에 `ACTIVE`로 추가 등록했다(삭제·`kill`·덮어쓰기 0건).
2. **`stage_r3` 읽기 전용 복사 및 SHA256 검증:**
   - `INBOX/20261115-CC-M3B-PRINCIPAL-GO/exe59_m3b/stage_r3/`의 8개 파일을 서버 새 경로 `/home/shoon/cts_e1_s5/exe59_m3b_20261115/stage_r3/`에 1회 SFTP 복사하고 `sha256sum -c SHA256SUMS`로 8/8 바이트 일치를 확인했다(`logs/stage_r3_sha256_verify.log`).
3. **스모크 실행 (1차 환경 점검 기록 보존 및 2차 `rc=0` 완주):**
   - 1차 시도(`out_r3_smoke`, `PYTHONPATH` 미설정): `ENC`(`rc=0`) 및 `C1`(`rc=0`, 2문항 `latents_C1.pt` SHA `609db2d3…`) 완료 뒤 `TRAIN C2` import 시점에 서버 재부팅으로 비워진 `/tmp/cts_x_stage` 의존 모듈(`g2v9_train`) 경로 누락(`ModuleNotFoundError`, `rc=1`)으로 중단되었다. 산출 폴더와 로그(`logs/smoke_attempt1_no_pythonpath/`)는 삭제·수정 없이 그대로 보존했다.
   - 2차 실행(`out_r3_smoke_v2`): 직전 EXE-58(`STATUS-EXE58-1`)에서 사용한 서버 읽기 전용 의존 모듈 폴더(`/home/shoon/cts_e1_s5/exe58_m3alite_20261113/deps`, 해시 `logs/deps_sha256.txt`)를 `PYTHONPATH`로 지정하고, `stage_r3` 파일은 1바이트도 수정하지 않은 채 실행해 전 단계(`ENC`, `C1`, `TRAIN C2` 20스텝, `LAT C2` 2문항, `SHA256SUMS_out`) `rc=0` 종료를 확인했다(`logs/smoke_v2/`).
4. **본 실행(`full`) 즉시 진입 (`DECISION` §2 4항):**
   - `smoke_v2` `rc=0` 확인 직후 동일 UUID(`GPU 5·6·7`)와 동일 `PYTHONPATH`로 `tmux:s5_exe40`(`exe59_full` 창)에서 `cc_m3b_run_r3.sh full`(`O=/home/shoon/cts_e1_s5/exe59_m3b_20261115/out_r3_full`)을 시작하고, 5분 주기 메모리·GPU 로깅 및 단일 연결 대기(R7-4, 300초 간격 점검)에 들어갔다.

## 2. 결과 표(숫자만)

### 2.1 스모크 실행 요약 (`smoke_v2`, 문항 `14, 29`, `NFE=20`, `steps=20`, `GPU 5`)

| 단계 | 산출 파일 | 문항 수 | 비유한 수 | 핵심 수치 | 출력 SHA256 앞 16자 | 종료 코드 |
|---|---|---:|---:|---|---|---:|
| `E_cut` | `e_cut.pt` | {ecut_meta['n_items']} | 0 | `scale_s={ecut_meta['scale_s']:.6f}`, `seq_len=(237, 227)` | `{ecut_meta['out_sha256'][:16]}` | 0 |
| `E_full` | `e_full.pt` | {efull_meta['n_items']} | 0 | `scale_s={efull_meta['scale_s']:.6f}`, `seq_len=(572, 233)` | `{efull_meta['out_sha256'][:16]}` | 0 |
| `C1` (`Z_cut`) | `latents_C1.pt` | {meta_c1['n_items']} | {meta_c1['n_nonfinite']} | `r_20_median={meta_c1['r_1000_median']:.6f}` (1차와 SHA 동일) | `{meta_c1['out_sha256'][:16]}` | 0 |
| `TRAIN C2` | `deq_state_C2.pt` | {man_c2['n_items_trained']} | 0 | `step0_loss={step0['loss']:.6f}` → `step19_loss={step_last['loss']:.6f}`, `elapsed_s={man_c2['elapsed_s']}` | `{meta_c2['deq_state_sha256'][:16]}` | 0 |
| `LAT C2` | `latents_C2.pt` | {meta_c2['n_items']} | {meta_c2['n_nonfinite']} | `r_last=(0.056184, 0.051155)`, `trainable_keys={meta_c2['n_trainable_keys']}` | `{meta_c2['out_sha256'][:16]}` | 0 |

### 2.2 서버 GPU 점유 등록 현황 (`/home/shoon/cts_e1_s5/GPU_CLAIMS.md`)

| 역할 | GPU 번호 | UUID | 초기 메모리(MiB) | 초기 프로세스 수 | 등록 상태 |
|---|---:|---|---:|---:|---|
| `UA` | 5 | `GPU-84d7eeb0-65e0-a5b1-d7db-d09ef59fe03a` | 19 | 0 | `ACTIVE` |
| `UB` | 6 | `GPU-f99bbac4-fb7d-cc1f-3edd-3495951ff44c` | 19 | 0 | `ACTIVE` |
| `UC` | 7 | `GPU-0eb58a21-c10d-3ad0-14c1-9e8b8b1ebf5b` | 19 | 0 | `ACTIVE` |

## 3. 불일치·결함 목록(파일, 줄, 재현 조건)

- **`stage_r3` 코드·해시·메타 연결 불일치: 0건** (`SHA256SUMS` 8개 항목 전수 일치, `meta_C1.e_cut_sha256 == meta_C2.enc31_sha256 == e_cut.pt.meta.out_sha256`, `C1` 스모크 1차·2차 출력 텐서 SHA256 `609db2d3…` 완전 일치).
- **스모크 1차 환경 경로 누락 (`logs/smoke_console.log`, `logs/smoke_attempt1_no_pythonpath/train_C2.log`):**
  - 재현 조건: `PYTHONPATH` 미지정 상태에서 `cc_m3b_train.py` 28행 `from g2v9_train import DATA` 실행 시 서버 재부팅으로 `/tmp/cts_x_stage`가 비워져 있어 `ModuleNotFoundError: No module named 'g2v9_train'` 발생(`rc=1`).
  - 조치: 기존 EXE-58 서버 실행과 동일하게 읽기 전용 의존 모듈 폴더 `/home/shoon/cts_e1_s5/exe58_m3alite_20261113/deps`를 `PYTHONPATH`에 지정하여 `stage_r3` 무수정 상태로 `smoke_v2`(`rc=0`)를 실행했고, 1차 폴더는 원형 보존했다.
- **초기 SSH 래퍼 호출 인자 분리 1건 (`shared/ssh_log.csv` 2026-11-15 14:09:08 행, `exit=255`):**
  - 재현 조건: PowerShell에서 따옴표가 포함된 다중 줄 문자열을 직접 전달할 때 로컬 인자 분리로 호스트명 해석 오류(`exit=255`, 원격 패킷 미전송)가 1회 기록되었다. 이후 60초 대기 규약(R7-1)을 지킨 뒤 Python `subprocess.run` 단일 인자 호출로 전환해 후속 SSH/SFTP 연결은 모두 `exit=0`으로 수행되었다.

## 4. 하지 못한 것과 이유

- **본 실행(`full`) 완료 산출물 회수:** 현재 서버 `tmux:s5_exe40`(`exe59_full`)에서 `GPU 5·6·7`로 실행 중이며, 종료 즉시 `D:\\AI\\cts_step3_local\\exe59_m3b\\` 및 `STATUS-EXE59-1`로 회수·대조할 예정이다.
- **CPU 탐침·관문 평가(`cc_m3b_q_eval_r4.py`, `cc_m3b_gate_r2.py`) 미수행:** `DECISION-CC-EXE59-GPU-GO-20261115.md` §3 지시에 따라 회수 후 CC가 수행한다.

## 5. 재현 명령

```powershell
# 로컬에서 STATUS-EXE59-0 요약·검증 및 SHA256 목록 재생성
python D:\\AI\\CTS_file\\INBOX\\20261115-AG-exe59-STATUS-0-SMOKE\\cite_exe59_status0.py
```

```bash
# 서버 스모크 실행 명령 (stage_r3 무수정, 읽기 전용 deps PYTHONPATH 연결)
export PYTHONPATH=/home/shoon/cts_e1_s5/exe58_m3alite_20261113/deps
export ST=/home/shoon/cts_e1_s5/exe59_m3b_20261115/stage_r3
export O=/home/shoon/cts_e1_s5/exe59_m3b_20261115/out_r3_smoke_v2
export UA=GPU-84d7eeb0-65e0-a5b1-d7db-d09ef59fe03a
export UB=GPU-f99bbac4-fb7d-cc1f-3edd-3495951ff44c
export UC=GPU-0eb58a21-c10d-3ad0-14c1-9e8b8b1ebf5b
bash "$ST/cc_m3b_run_r3.sh" smoke
```

## 6. 산출물 SHA256

| 상대 경로 (`INBOX/20261115-AG-exe59-STATUS-0-SMOKE/` 기준) | 크기 (bytes) | SHA256 |
|---|---:|---|
{sha_rows}

## 7. 의견(판정 아님)

- 스모크 2문항(`q0014`, `q0029`)에서 답 상자 절단 전후 시퀀스 길이(`572 → 237`, `233 → 227`), `E_cut`·`C1`·`C2` 간 메타 해시 체인, 비유한 텐서 `0`건이 모두 확인되었으며, 현재 진행 중인 `full` 실행이 끝나는 대로 `STATUS-EXE59-1`로 전체 산출물과 SHA256 대조표를 제출하겠다.
"""

    for h in REQUIRED_HEADERS:
        assert h in md, f"Missing required header: {h}"

    for bad in FORBIDDEN:
        assert bad not in md, f"Forbidden substring found in MD: {bad}"
        assert bad not in json.dumps(summary, ensure_ascii=False), f"Forbidden substring in JSON: {bad}"

    md_path = os.path.join(OUT_DIR, "STATUS-EXE59-0-SMOKE.md")
    with open(md_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(md)

    # Write final SHA256SUMS.txt covering all files in OUT_DIR (excluding SHA256SUMS.txt itself)
    all_entries = []
    for root, _, files in os.walk(OUT_DIR):
        for fn in sorted(files):
            if fn == "SHA256SUMS.txt":
                continue
            full_p = os.path.join(root, fn)
            rel_p = os.path.relpath(full_p, OUT_DIR).replace("\\", "/")
            all_entries.append((rel_p, sha256_file(full_p)))
    all_entries.sort(key=lambda x: x[0])

    with open(os.path.join(OUT_DIR, "SHA256SUMS.txt"), "w", encoding="utf-8", newline="\n") as f:
        for rp, sh in all_entries:
            f.write(f"{sh}  {rp}\n")

    print(f"OK: generated STATUS-EXE59-0-SMOKE.md ({len(md)} chars) and SHA256SUMS.txt ({len(all_entries)} files)")


if __name__ == "__main__":
    main()
