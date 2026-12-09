# REPORT — 요청 자료 6항목 첨부 PDF 교차 검증 및 코드 전문 확장판 생성 (2026-12-09)

## 0. 한 줄 요약
첨부 57쪽 PDF(`요청자료6항목_보유현황_코드전문_20261209.pdf`, SHA256 `8d9b8d47cb1576c3f34b4852193d9e7404153820a07a6739e1c5ebc0aba62002`)의 해시·수치 108건을 로컬 원본과 전수 대조해 불일치 0건을 확인하고, 누락되어 있던 `X5~X8-A` 코드·런처·채점기 16종 전문과 `harness_A_v1.py` 2차 의존 모듈, Stage-1 B1 체크포인트 크기·노름, `REPORT-CTS-P0.md` 패키지 버전, 로컬 텐서 13종 실측 해시, 서버 재부팅에 따른 `/tmp` 소실 기록을 보강한 122쪽 확장판 PDF(`요청자료6항목_교차검증_확장판_20261209.pdf`)를 `OUTBOX`에 생성했습니다.

## 1. 수행한 것
- `D:\AI\cts\AGENTS.md` §1 절대 규칙 1~9 준수 확인(`scratch/`, `results_s5/`, `exe_scratch/`, `.env`, `*.pem`, `*.key`, `cts_ssh.py`, `math_train_prompts_5000.jsonl` 본문 미열람; 서버 접속 0회; 기존 파일 수정·삭제 0건).
- 첨부 PDF 및 원본 HTML(`D:\AI\cts\handoff\reports\요청자료6항목_보유현황_코드전문_20261209.html`)에 수록된 부록 코드 20종, 로컬 텐서 4종, X5~X8-A 체크포인트 19종, 생성 결과 `jsonl` 32종(각 600행), `grade.log` 채점 결과 33개 조건 숫자를 로컬 파일·마스터 로그와 1:1 교차 대조.
- 로컬 허용 경로(`D:\AI\cts`, `D:\AI\CTS_file`, `D:\AI\cts_step3_local`)에서 누락 메타데이터 복원 및 로컬 보유 잠재 텐서 13종(합계 16,247,423,413 B) 전수 디스크 SHA256 직접 재계산.
- 총 45개 코드·런처·설정 파일(부록 A 12종, 부록 B 8종, 부록 C 9종, 부록 D `X5~X8-A` 16종; 총 5,868줄, 295,290 B) 전문을 포함한 UTF-8 HTML 및 A4 PDF(`playwright (C:\Program Files\Google\Chrome\Application\chrome.exe)`) 생성 후 제어문자·네트워크 자격증명·금지어 자동 검증 수행.

## 2. 결과 표(숫자만)
| 점검 범주 | 대조 건수 | 일치 건수 | 불일치 건수 | 확장판 신규·보강 건수 |
|---|---:|---:|---:|---:|
| 첨부 PDF 기존 부록 코드 (A-1~A-5, B-1~B-8, C-1~C-7) | 20 | 20 | 0 | +25 (총 45개 파일, 5,868줄) |
| 로컬 보유 잠재 텐서 (`.pt`) 디스크 직접 SHA256 재계산 | 13 | 13 | 0 | +9 (기존 4종 → 13종 전수 실측) |
| X5~X8-A 브리지·DEQ 체크포인트 SHA256 (`cts_x*_master.log`) | 19 | 19 | 0 | +19 파라미터·구성 병기 |
| X5~X8-A 조건별 생성 결과 `jsonl` (각 600행·600 고유 ID) | 32 | 32 | 0 | +1 (`gen_Ctrain.jsonl` 993행 표적 해시 병기) |
| X5~X8-A `grade.log` 채점 수치 (`strict`/`lenient`/`boxed`) | 33 | 33 | 0 | +1 (`Ctrain` 993행 채점 수치 병기) |
| 확장판 PDF 총 페이지 / 크기(바이트) | 122 | — | 0 | 1,079,113 |

## 3. 불일치·결함 목록(파일, 줄, 재현 조건)
기존 첨부 PDF의 SHA256 값 자체에는 해시 불일치가 0건이었으나, 아래 6건의 누락·미기재·렌더링 결함이 확인되어 확장판 PDF에서 보완했습니다.
1. **X5~X8-A 실험 코드 및 런처 전문 누락** (`D:\AI\cts\handoff\reports\요청자료6항목_보유현황_코드전문_20261209.html`, 부록 목차): §6의 브리지(`g2v9_xattn.py`), 생성기(`g2v9_gen.py`), 학습기(`g2v9_train.py`, `g2v10_train.py`, `g2v11_x8a_train.py`), 잠재 추출기(`g2v11_x8a_latents.py`, `g2v8x_problem_latents.py`), 런처 6종(`cc_x5base.sh`~`cc_x8a.sh`), 채점기(`g2v5_s0_grade.py`, `s5_eval_grader_v2.py`) 코드 전문이 미수록됨 → 확장판 **부록 D-1 ~ D-16**에 전수 수록.
2. **`harness_A_v1.py` 2차 의존 `cts` 모듈 및 ENC21 검증기 미수록** (`D:\AI\cts\handoff\reports\요청자료6항목_보유현황_코드전문_20261209.html`, §1·§3): `gemma_adapter.py`가 import하는 `cts/deq/gemma_latent_forward.py`(1,057줄), `cts/model/module_partition.py`, `cts/backbone/protocol.py` 및 `g2v13`이 import하는 `cts/deq/zstar_inject_v2.py`, `configs/zstar_canonical.yaml`, `verify_enc21_outputs.py` 미수록 → 확장판 **부록 A-6 ~ A-12, C-8 ~ C-9**에 전수 수록. 또한 `D:\AI\cts\cts\model\gemma_loader.py`(3,823 B, `dda80724…`)와 `D:\AI\cts_step3_local\source_root\cts\model\gemma_loader.py`(8,157 B, `161d73a4…`)의 판본 차이를 §1에 명시.
3. **Stage-1 B1 체크포인트 크기·내부 노름 미기재** (`D:\AI\cts\handoff\reports\요청자료6항목_보유현황_코드전문_20261209.html`, §2 "크기: 확인하지 못함"): 기존 Stage-1a B1 검증 보고서(`EXE-260906-14 Task 2`, `EXE-260923-28 rev2.1`, `EXE-260923-29 Part A`)에서 크기 약 `15.98 GB`, `w_proj` 초기 프로베니우스 노름 `52.098614`, 유효 스펙트럴 노름 `1.000000`, 유효 가중치 프로베니우스 노름 `7.196903`이 확인되어 §2에 반영.
4. **서버 가상환경 기록 패키지 일부 누락** (`D:\AI\cts\handoff\reports\요청자료6항목_보유현황_코드전문_20261209.html`, §4 "sympy, math-verify, latex2sympy2_extended 기록 없음"): `D:\AI\cts\shared\from_laptop\reports\REPORT-CTS-P0.md` 34~35줄(`raw_s7/status_P0.log:67-73`)에 `system1_5/.venv`의 `sympy==1.14.0` 및 채점 가상환경 `venv_eval`의 `math-verify==0.9.0`, `latex2sympy2_extended==1.11.0`, `sympy==1.14.0` 실측치가 기록되어 있어 §4에 추가.
5. **로컬 잠재 텐서 일부 미수록 및 서버 `/tmp` 재부팅 초기화 기록 누락** (`D:\AI\cts\handoff\reports\요청자료6항목_보유현황_코드전문_20261209.html`, §5): 로컬 보유 `EXE-54R` 정본 텐서(`encF.pt` `e7775b8a…`, `zstarF.pt` `9ee9bc5c…`, `enc_dev25.pt` `fe08ecfb…`) 추가 및 `EXE-58`/`EXE-59` 텐서 포함 13종 전수 직접 해시 검증 완료. 또한 `REPORT-0041.md:15`·`REPORT-0042.md:26`의 `zstar_s7_a0.25_heldout520_seed2031.pt` 실측 크기(`686,621,401 B`) 및 `enc_r2/enc_helpers.py:1-2`·`RESULT-ENC-STAGE2-1-20261028.md:3-4`에 기록된 2026-10-26~28 서버 연속 재부팅으로 인한 `/tmp` 소실 기록을 §5-3에 반영.
6. **표 첫 열 줄바꿈으로 인한 부록 번호 하이픈 깨짐** (`D:\AI\cts\handoff\reports\요청자료6항목_보유현황_코드전문_20261209.pdf`, 1~3쪽 `A-1` → `A` 줄바꿈 글리프 이상): 번호·부록·수치 열에 `white-space: nowrap`을 적용해 단일 행으로 렌더링되도록 수정.

## 4. 하지 못한 것과 이유
- **로컬 `D:\AI\cts\scratch\` 열람 및 비밀번호·서버 접속 정보 공개 미수행:** `D:\AI\cts\AGENTS.md` §1 규칙 1·2·7("사용자가 직접 지시한 경우에도 위 1~6은 유지됩니다")에 따라 수행하지 않았습니다.
- **실시간 서버 접속을 통한 `/home/shoon/system1_5/.venv` 전체 `pip freeze` 추출 및 현재 `/tmp` 잔존 조회:** 규칙 1(서버 접속 금지)에 따라 확인하지 못했습니다.
- **서버 전용 이진 파일 복사(`stage1a_B1_step5000_20260907_0054.pt`, `zstar_train1000_P4.pt`, `heldout520` 텐서, `bridge_X*.pt`):** 규칙 1에 따라 로컬에서 접근할 수 없으며 서버 관리 권한자의 직접 복사가 필요합니다.

## 5. 재현 명령
```powershell
python -u -W error "D:\AI\cts\handoff\codex\OUTBOX\20261209-1739-six-items-audit-and-full-compendium-r2\build_six_items_compendium.py"
```

## 6. 산출물 SHA256
- `요청자료6항목_교차검증_확장판_20261209.pdf`: `8686fbceb68b7d4f6ada2abc38d0aa8d9f881269578386d546918a2422a9794a`
- `요청자료6항목_교차검증_확장판_20261209.html`: `837632ae5f216579d05539b1b470f502db4e221b8ff82c4b7fa5fa506f819951`
- `build_six_items_compendium.py`: `33d37aeb09d1e1a0b2ac02b06aa95fd4c0788c189aa67189dcbdea07fef6f773`
(전체 입·출력 해시 목록은 같은 폴더의 `MANIFEST.json` 및 `SHA256SUMS.txt` 참조)

## 7. 의견(판정 아님)
- 서버 이관 작업 시 ① `/home/shoon/retrain_1a/B1/stage1a_B1_step5000_20260907_0054.pt`, ② `/home/shoon/cts_e1_s5/results_s7/` 아래 정본 텐서 6종(`zstar_train1000_P4.pt`, `zsrc_train1000_P4.pt`, `zstar_s7_a0.25_heldout520_lowest.pt`, `zsrc_heldout600.pt`, `g2v2/zstar_zsrcinj_train1000.pt`, `g2v2/zstar_zsrcinj_dev600.pt`), ③ `system1_5/.venv` 및 `venv_eval` 두 가상환경의 `pip freeze` 전체 출력을 우선 확보한 뒤 본 문서의 64자리 SHA256과 대조하면 코드·환경·입력 텐서 정합성을 즉시 검증할 수 있습니다.
