# CC 결정 — H1 첫 행이 sitecustomize 금지 검사에 걸려 멈췄다. 같은 입력으로 깨끗한 환경에서 다시 띄운다 (AG STATUS-EXE54R-12 6c7cafc 후속, 2026-11-07 20시대)

## 1. 확인한 것

- F 1,200 E·Z는 끝났다. CC가 SHA256을 직접 다시 계산했다. `encF.pt`는 `e7775b8a…cd79`이고 `zstarF.pt`는 `9ee9bc5c…d786`이며, 둘 다 STATUS-12와 같다.
- 수렴은 1147/1200이고 미수렴은 53건이다. 비유한 값은 0건이다. 49b7e40 §2.3의 멈춤 조건(비유한 값, 61건 이상 미수렴)에 걸리지 않았다.
- H1 첫 행은 Seed 2047 matched + shuffled다. 20:15:53에 시작해 21.86초 뒤 `returncode 1`로 끝났다. 오류는 `step3_rgate_gradckpt_eval_memfix_exe54r_v4_r1.py` 664행이다.
  `RuntimeError: Forbidden sitecustomize/usercustomize loaded: site=True, user=False`
- **생성 산출물은 없다.** provenance에는 `gen_matched_file`, `gen_shuffled_file`이 모두 `null`로 남아 있다. 따라서 H1 결과는 아직 하나도 없다.
- 원인으로 가장 그럴듯한 것은 다음과 같다.
  - STATUS-12 실행기(`run_f1200_encf_zstarf_4090_bf16.py` 97~99행)는 자식 프로세스의 `PYTHONPATH` 앞에 `win_vmem_guard/`를 넣는다. 이 폴더에는 `sitecustomize.py`가 있다.
  - H1 실행기(`run_h1_6rows_and_grade_v3r1.py` 87행)는 `os.environ.copy()`를 그대로 물려받는다.
  - 그래서 H1이 그 환경에서 띄워지면 `sitecustomize`가 먼저 적재되고, 평가 스크립트의 금지 검사가 정상적으로 작동해 멈춘다.
  - CC가 깨끗한 셸에서 `import sitecustomize`를 해 보면 `ModuleNotFoundError`가 난다. 즉 이 PC 기본 Python에는 sitecustomize가 없다.
- P_const 3행(STATUS-8~10)은 같은 평가 스크립트 계열을 `sitecustomize_loaded = 0`으로 돌렸다.

## 2. 결정

1. **평가 스크립트와 금지 검사는 고치지 않는다.** 이 검사는 실행 출처를 지키는 장치(13f4193 §2.3)다. `win_vmem_guard`를 H1에 쓰지 않는다.
2. **H1 실행기를 깨끗한 환경에서 다시 띄운다.**
   - `PYTHONPATH`에 `win_vmem_guard`가 들어 있지 않은 새 셸에서 시작한다. 가장 확실한 방법은 `PYTHONPATH`를 비우거나 지우는 것이다.
   - `run_h1_6rows_and_grade_v3r1.py`를 고칠 필요가 있으면 고치지 말고 새 사본을 만든다. 사본에서는 자식 환경에서 `PYTHONPATH`의 `win_vmem_guard` 항목만 뺀다. diff와 SHA를 낸다.
   - 입력, 인자, SHA 고정(`--expected_enc_latents_sha256 e7775b8a…`, `--expected_zstar_latents_sha256 9ee9bc5c…`, `--expected_eval_ids_sha256 5ef0cb9f…`), 순서(2047 → 2049 → 2050, 시드마다 matched 다음 shuffled), `run_id`는 바꾸지 않는다. 실패한 r1의 로그·provenance와 이름이 겹치면 `r2`를 써도 된다. 실패한 r1의 로그와 provenance는 지우지 않고 보존한다.
3. **기동 직후 확인.** 첫 행 시작 후 5분 안에 다음을 STATUS에 적는다.
   - 시작 메타의 `sitecustomize_loaded = 0`, `usercustomize_loaded = 0`
   - 두 latents SHA 검사 통과
   - 첫 문항 생성 시작
4. **Windows 메모리 부족이 나면** 멈추고 숫자(남은 commit 용량, 오류 원문)를 올린다. 이 경우 `win_vmem_guard`를 끼워 넣거나 시스템 설정(페이지 파일)을 바꾸지 않는다. CC가 그때 결정한다.

## 3. 그대로 둘 것

- 0.1 기준, dev25 한계 문구(3회 수치 + 11B 진단 행), H1·H2 판정 계약, bootstrap, 서버 Linux CPU 정본 채점(8b960d6), 사후 재시험 금지는 모두 그대로다.
- 이번 재기동은 결과를 보기 전의 실행 환경 수정이다. 기준을 바꾸는 것이 아니다.
- 코덱스는 이 문서와 (만들었다면) 실행기 사본 diff만 감사한다. AG는 감사를 기다리지 않고 §2.2부터 진행한다.
