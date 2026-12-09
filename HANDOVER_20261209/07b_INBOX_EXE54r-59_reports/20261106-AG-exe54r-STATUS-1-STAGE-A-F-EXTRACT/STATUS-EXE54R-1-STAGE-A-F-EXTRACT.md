# STATUS-EXE54R-1-STAGE-A-F-EXTRACT — `EXE-261106-54R` 단계 A 집합 `F` 추출·제외표·재현 스크립트 보고

## 0. 한 줄 요약
Principal 승인 부기가 반영된 `D:\AI\cts\AGENTS.md` (`2c400faf464ba16a376c2de94e7c3e4198aeadb91b2014dbf101d6d3952b4586`) 및 CC 재지시 `EXE-261106-54R-FRESH-SPLIT-Z-CONFIRM.md` (`ce4dfad7b177960cd6d0d7d03f88b947431bfb44a5293023c150283d79097c11`) §2에 따라 `data/stage2/math_train_prompts_5000.jsonl` (`f2cf899a4e26ec3ba645b2b825ebd3c7249400c0aca399e3a50e7df976c921df`, 총 `5000`문항)에서 `configs/` 및 `results_s7/` 전수 JSON 스캔(`41`개 파일 중 ID 포함 `28`개 파일)으로 합집합 `3242`문항을 제외하고 남은 `1758`문항에 대해 잠금 채점기(`90cc93e4b76704b209291ac43999a3f829ac79f7234c60362f95bccadd12fa13`) `_extract_boxed` 적격성 검사(제외 `0`건, 적격 풀 `1758`문항)를 거쳐 오름차순 정렬 후 `random.Random(20261105)`로 섞은 앞 `1200`문항을 `F_ids.json` (`5ef0cb9fdc4eaacc2086f397b2371f725dc477d1e509489162ecb12868cb0f21`)으로 추출·게시하며, 지시서 §6에 따라 대기 없이 곧바로 단계 B (`encF.pt`·`zstarF.pt` 재현 검사 및 생성)로 진입함.

---

## 1. 수행한 것
1. **착수 전 `D:\AI\cts\AGENTS.md` 새 SHA256 기록 (`EXE-261106-54R` L5 준수)**:
   - `D:\AI\cts\AGENTS.md` SHA256: `2c400faf464ba16a376c2de94e7c3e4198aeadb91b2014dbf101d6d3952b4586` (`stage_a_f_extraction_manifest.json:L8`).
   - 수신 지시서 `INBOX/20261025-0210-CC-x8a-rootcause/EXE-261106-54R-FRESH-SPLIT-Z-CONFIRM.md` SHA256: `ce4dfad7b177960cd6d0d7d03f88b947431bfb44a5293023c150283d79097c11` (`stage_a_f_extraction_manifest.json:L10`).
2. **원천 데이터 확인 및 봉인 경계 준수 (`EXE-261106-54R` §2.1 & Codex `e37d2ec` §3.3)**:
   - 원천 파일: `data/stage2/math_train_prompts_5000.jsonl` (`f2cf899a4e26ec3ba645b2b825ebd3c7249400c0aca399e3a50e7df976c921df`, 총 `5000`문항, `stage_a_f_extraction_manifest.json:L16`).
   - MATH test split 및 봉인 시험(`held-out 80` + `MATH-500`) 열람 건수: `0`건 (`math_test_split_opened=False`, `sealed_heldout80_or_math500_opened=False`).
   - `F` 문항 본문(`prompt`) 및 정답(`solution` / `gold`) 화면·보고서 출력 건수: `0`건 (`f_prompt_or_gold_printed=False`).
3. **`configs/`·`results_s7/`·`data/s5_items_400.json` 전수 JSON 스캔 및 제외 (`EXE-261106-54R` §2.2)**:
   - 스캔 대상 JSON 파일 총 `41`개(문항 ID 목록·키 포함 `28`개, 설정 전용 비-ID JSON `13`개)를 빠짐없이 전수 검사하여 아래 §2.2 표에 기록함.
   - 제외 합집합 크기: `3242`문항 (`s7_train_993.json` `993` + `p6_item_order.json` `600` + `g2v2_exclude.json` 추가분 `649` = `2242`, 여기에 `g2v2_fresh1000.json` `1000` 합산 = `3242`).
   - ID 제외 후 남은 후보 수: `1758`문항 (`stage_a_f_extraction_manifest.json:L45`).
4. **잠금 채점기(`90cc93e4`) 기반 적격성 검사 (`EXE-261106-54R` §2.3)**:
   - 잠금 채점기 `scripts/s5_eval_grader_v2.py` (`90cc93e4b76704b209291ac43999a3f829ac79f7234c60362f95bccadd12fa13`)의 `_extract_boxed(solution)` 함수 및 `parse_boxed_answer_strict`, `answer_only_v2.build_answer_only_v2_item`, `solution_v1.build_solution_v1_item(max_target_tokens=None, max_seq_len=4096)`로 후보 `1758`문항을 전수 검사함.
   - 전체 `5000`문항 중 `_extract_boxed(solution)`이 `None`인 문항은 `2`개(`[888, 1011]`)이며, 두 문항 모두 §2.2 제외 목록(`g2v2_exclude.json` 및 `s7_train_993.json`)에 이미 포함되어 후보 `1758`문항 내 부적격 제외 건수는 `0`건임(적격 풀 `1758`문항, `stage_a_f_extraction_manifest.json:L76`).
5. **집합 `F` 정렬·셔플·추출 및 인덱스 대응 검증 (`EXE-261106-54R` §2.4–2.5 & Codex `e37d2ec` §3.3)**:
   - 적격 풀 `1758`문항을 오름차순 정렬(정렬 목록 SHA256 `0d10b20f9da5c1bb8587ebd9dead0d5a419d915a4c5c8a4b0c7d0bd2bc278c91`)한 뒤 `random.Random(20261105)`로 섞고 앞에서 `1200`개를 선택하여 `F_ids.json` (`5ef0cb9fdc4eaacc2086f397b2371f725dc477d1e509489162ecb12868cb0f21`, 섞인 순서 그대로)에 저장함.
   - `F_ids.json`의 `1200`개 문항 전수에 대해 JSONL 비공백 줄 인덱스 `q` (`0 <= q < 5000`), `answer_only_v2.load_authorized_records` 레코드, `encF.pt`/`zstarF.pt` 키 `q{q:04d}`가 `1:1` 일치함을 확인함(`f_index_and_q_key_verified_count=1200`).
   - 과거 노출 이력 교차 확인(Codex `e37d2ec` §3.3): 이 `1758`문항 풀은 `s7_train_993`, `p6_item_order.json` (`dev600`), `enc31.pt`, `zstar31.pt` 및 모든 X-계열·Step 3·Step 3S 실험과 겹침이 `0`건임(`step3_step3s_x_series_enc21_exposure_count=0`). 단, 구 파이프라인 참고 기록으로 `shared/reports/RESULT-G2v4-confirm.md:L5` (`2204b72f678b58045b1069c2b24ae73a7cc8bb2f8669037ed90c20e178597a0b`) 및 `scripts/g2v4_select_fresh_v2.py:L27-L51` (`e9d133b550a92322b38fc7f66ab440d37a472a5cf4587f1c98e5824066c470f3`)에서 `set(range(5000)) - g2v2_exclude - g2v2_fresh1000` 여집합(`1,758`문항, 서버 `configs/g2v4b_fresh.json`)이 구 M7 평가에 1회 사용된 바 있음을 함께 기록함(`stage_a_f_extraction_manifest.json:L111`).

---

## 2. 결과 표(숫자만)

### 2.1 단계 A 집합 `F` 추출 요약표
| 항목 | 값 | 근거 파일 및 줄 번호 |
| :--- | :--- | :--- |
| `AGENTS.md` SHA256 (`2026-11-06` 부기 반영본) | `2c400faf464ba16a376c2de94e7c3e4198aeadb91b2014dbf101d6d3952b4586` | `stage_a_f_extraction_manifest.json:L8` |
| `EXE-261106-54R-FRESH-SPLIT-Z-CONFIRM.md` SHA256 | `ce4dfad7b177960cd6d0d7d03f88b947431bfb44a5293023c150283d79097c11` | `stage_a_f_extraction_manifest.json:L10` |
| 원천 JSONL (`data/stage2/math_train_prompts_5000.jsonl`) SHA256 | `f2cf899a4e26ec3ba645b2b825ebd3c7249400c0aca399e3a50e7df976c921df` | `stage_a_f_extraction_manifest.json:L14` |
| 원천 JSONL 전체 문항 수 | `5000` | `stage_a_f_extraction_manifest.json:L16` |
| 스캔한 JSON 파일 수 (전체 / ID 포함 / 비-ID 설정) | `41 / 28 / 13` | `stage_a_f_extraction_manifest.json:L37-L39` |
| 제외된 고유 문항 ID 합집합 수 (`total_unique_excluded_ids`) | `3242` | `stage_a_f_extraction_manifest.json:L44` |
| ID 제외 후 남은 후보 문항 수 (`remaining_after_id_exclusion`) | `1758` | `stage_a_f_extraction_manifest.json:L45` |
| 잠금 채점기 (`scripts/s5_eval_grader_v2.py`) SHA256 | `90cc93e4b76704b209291ac43999a3f829ac79f7234c60362f95bccadd12fa13` | `stage_a_f_extraction_manifest.json:L25` |
| 후보 `1758`문항 중 부적격 제외 수 (`total_ineligible_in_candidate_pool`) | `0` | `stage_a_f_extraction_manifest.json:L75` |
| 적격 후보 풀 크기 (`eligible_pool_size`) | `1758` | `stage_a_f_extraction_manifest.json:L76` |
| 적격 후보 풀 오름차순 목록 SHA256 (`eligible_pool_sorted_sha256`) | `0d10b20f9da5c1bb8587ebd9dead0d5a419d915a4c5c8a4b0c7d0bd2bc278c91` | `stage_a_f_extraction_manifest.json:L77` |
| 셔플 시드 (`random.Random`) | `20261105` | `stage_a_f_extraction_manifest.json:L82` |
| 추출된 `F` 문항 수 (`selected_f_count`) | `1200` | `stage_a_f_extraction_manifest.json:L85` |
| `F_ids.json` SHA256 (섞인 순서 그대로) | `5ef0cb9fdc4eaacc2086f397b2371f725dc477d1e509489162ecb12868cb0f21` | `stage_a_f_extraction_manifest.json:L87` |
| `F_ids` 오름차순 정렬 시 SHA256 (`f_ids_sorted_sha256`) | `2a5fc9bdc94ed54c3db6a56709d6be43aa2aaea7eb2098777cc10d361779d44a` | `stage_a_f_extraction_manifest.json:L88` |
| `F_ids` 최솟값 / 최댓값 / 앞 5개 / 뒤 5개 | `180 / 4986 / [778, 2038, 1021, 4622, 4055] / [2936, 4337, 971, 3010, 4086]` | `stage_a_f_extraction_manifest.json:L89-L104` |
| `F` 순서 기준 `shift=1` 기증자 맵 SHA256 / 자기 기증 수 | `be3f03b157e704e80f3e13052a3c4dd480b4ae184c85583d5a62c6dd9834653d` / `0` | `stage_a_f_extraction_manifest.json:L106-L107` |
| `F`와 제외 합집합(`3242`) 겹침 수 | `0` | `stage_a_f_extraction_manifest.json:L46` |

### 2.2 제외 목록 전수 표 (`configs/` · `results_s7/` · `data/s5_items_400.json`)
| 순번 | 파일 경로 (상대 표기) | 파일 SHA256 | 스키마 분류 | ID 포함 여부 | 파일 내 고유 ID 수 | 직전 합집합 대비 순증 제외 수 | 누적 제외 합집합 수 | 근거 줄 번호 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `1` | `configs/s7_train_993.json` | `3088a153f1d7ffabf77423a9354cd97795b9dae2daa7f429255bacfd4293784c` | `json_int_list` | `True` | `993` | `993` | `993` | `stage_a_f_extraction_manifest.json:L122` |
| `2` | `results_s7/p6_item_order.json` | `6c76ddb7cc4a1ee901291eee76ed99763ec5ebfec202cb30ba17f9bcee487e7c` | `dict_keys:indices` | `True` | `600` | `600` | `1593` | `stage_a_f_extraction_manifest.json:L133` |
| `3` | `configs/g2v2_exclude.json` | `1c63770e08ae1e9990ea959be206eb21d76d8280fe7138accff00bea4e38a8b2` | `dict_keys:indices+anchors` | `True` | `2242` | `649` | `2242` | `stage_a_f_extraction_manifest.json:L144` |
| `4` | `configs/g2v2_fresh1000.json` | `35683874284b371c6641e1280b92e6a69292a2dc5d89585158154a45b41cb3db` | `dict_keys:indices` | `True` | `1000` | `1000` | `3242` | `stage_a_f_extraction_manifest.json:L155` |
| `5` | `configs/autopilot_autonomous.json` | `311e023cc9d943477fcf1956f02f51d1bc9281964c147bac7f315da3064b3e21` | `no_id_list` | `False` | `0` | `0` | `3242` | `stage_a_f_extraction_manifest.json:L166` |
| `6` | `configs/diag_d4_train40.json` | `c6d5985d5a7f3b84fecab4394f6ef91aa98d2f2f1e23b711412b97cd38387037` | `dict_keys:indices` | `True` | `40` | `0` | `3242` | `stage_a_f_extraction_manifest.json:L177` |
| `7` | `configs/g2v2_compute_shard0.json` | `68de9c659e1a5a0bd73db379ba1d6a27540342467a94ccc2cb8780955e5b9a61` | `dict_keys:indices` | `True` | `267` | `0` | `3242` | `stage_a_f_extraction_manifest.json:L188` |
| `8` | `configs/g2v2_compute_shard1.json` | `46edbcb0057f81820a3617705251152f6088a7b63065f42734aaa76ab9ce44d5` | `dict_keys:indices` | `True` | `267` | `0` | `3242` | `stage_a_f_extraction_manifest.json:L199` |
| `9` | `configs/g2v2_compute_shard2.json` | `c14f38779715cfa62f68b1c74261f5bed30840b9dc1d420489c3942869e83edd` | `dict_keys:indices` | `True` | `267` | `0` | `3242` | `stage_a_f_extraction_manifest.json:L210` |
| `10` | `configs/g2v2_compute_shard3.json` | `504df8cb83a7ddeb7e6bb841292982298579f26ebffe91aa0d05203ac8021ded` | `dict_keys:indices` | `True` | `267` | `0` | `3242` | `stage_a_f_extraction_manifest.json:L221` |
| `11` | `configs/g2v2_compute_shard4.json` | `72e9cf769aa6aee179256176812a6d5c6323972fe51cb2cad8fd4acce8d7d213` | `dict_keys:indices` | `True` | `266` | `0` | `3242` | `stage_a_f_extraction_manifest.json:L232` |
| `12` | `configs/g2v2_compute_shard5.json` | `fef6336a2e2e07b7cf708774e30aa50d806f315f5029063ea83c43934c196e12` | `dict_keys:indices` | `True` | `266` | `0` | `3242` | `stage_a_f_extraction_manifest.json:L243` |
| `13` | `configs/g2v2_dev600.json` | `60b501ec99c6385e4ff03f153840eb4748525f51735b5e9966f1bd7962eb3aaf` | `dict_keys:indices` | `True` | `600` | `0` | `3242` | `stage_a_f_extraction_manifest.json:L254` |
| `14` | `configs/g2v2_fresh1000_shard0.json` | `f4417d21de92d6a0b3c98d5fa850217f977a4f475405ac6472954cd9388b075d` | `dict_keys:indices` | `True` | `334` | `0` | `3242` | `stage_a_f_extraction_manifest.json:L265` |
| `15` | `configs/g2v2_fresh1000_shard1.json` | `fee4f45a92bd8e8690cceaf8cd29d57a5daf53d5230d01aefaa59818206a976f` | `dict_keys:indices` | `True` | `333` | `0` | `3242` | `stage_a_f_extraction_manifest.json:L276` |
| `16` | `configs/g2v2_fresh1000_shard2.json` | `a256039bfcc05b1f89c9e94d669abdd2617eb3aaac04a095bf4936c1ad6a2dc1` | `dict_keys:indices` | `True` | `333` | `0` | `3242` | `stage_a_f_extraction_manifest.json:L287` |
| `17` | `configs/g2v2_server_json_union.json` | `cb251b1a500c9bbfb201a700d737ec7888e8ba068d32f897e7a1d93527105223` | `dict_keys:indices` | `True` | `2240` | `0` | `3242` | `stage_a_f_extraction_manifest.json:L298` |
| `18` | `configs/notifications.json` | `ed78c49bcfc33d4f5275e3760b30d51eade07b05e5949d9ef88b1b377a6065ff` | `no_id_list` | `False` | `0` | `0` | `3242` | `stage_a_f_extraction_manifest.json:L309` |
| `19` | `configs/p6r_repro_A.json` | `057bca945527f16c5b0e754ffa09509e5f9cf8a52acd71ef9bec0f382fdeb885` | `dict_keys:indices` | `True` | `5` | `0` | `3242` | `stage_a_f_extraction_manifest.json:L320` |
| `20` | `configs/p6r_repro_C.json` | `c9ce4d0952e1ed89140037d73c2bb3d5564601483ce73765693129799ab30a24` | `dict_keys:indices` | `True` | `5` | `0` | `3242` | `stage_a_f_extraction_manifest.json:L331` |
| `21` | `configs/p6r_repro_E1.json` | `80c4a63aed378a938602e629e7151868ea2f00f6a568e8f0cf6ec2771ff5a5e0` | `dict_keys:indices` | `True` | `5` | `0` | `3242` | `stage_a_f_extraction_manifest.json:L342` |
| `22` | `configs/s5_heldout_80.json` | `27899edbea218b46bc0a5caabada4eb1c1c9dcc17772c001de43374cb208b8c5` | `dict_keys:indices+heldout_indices` | `True` | `80` | `0` | `3242` | `stage_a_f_extraction_manifest.json:L353` |
| `23` | `configs/s7_new_heldout_520.json` | `48abce650791c781da254a490b0f25e60dfc2a777bc77053eaf20e23b1176988` | `dict_keys:indices` | `True` | `520` | `0` | `3242` | `stage_a_f_extraction_manifest.json:L364` |
| `24` | `configs/s7_new_train_680.json` | `049ee2db0aa14668914248e9bb0a81ec5948caf97948ce9fa495308c556dcc57` | `dict_keys:indices` | `True` | `680` | `0` | `3242` | `stage_a_f_extraction_manifest.json:L375` |
| `25` | `configs/s7_train1000_kstar_replay_325.json` | `550250e399ea96560b8360cdbdd539a82983a25fb435f994d0319da10a8a7862` | `dict_keys:indices` | `True` | `325` | `0` | `3242` | `stage_a_f_extraction_manifest.json:L386` |
| `26` | `configs/s7_train_1000.json` | `adb09419c69bda0ca9e6e3975d2eae6fb8d6a7c6dea934cb0aab2a897722c94f` | `dict_keys:indices` | `True` | `1000` | `0` | `3242` | `stage_a_f_extraction_manifest.json:L397` |
| `27` | `configs/x3_train200.json` | `3206c7bdeccd9d300ec963256bd5e7432f68e9ce8cc76bd32860f96f67eaafc2` | `json_int_list` | `True` | `200` | `0` | `3242` | `stage_a_f_extraction_manifest.json:L408` |
| `28` | `configs/x5_train993_shard0.json` | `53fb3d719fe09e5cb08a3e2db1cd70c22587b9234de62141c51c4b16d1a1a826` | `json_int_list` | `True` | `500` | `0` | `3242` | `stage_a_f_extraction_manifest.json:L419` |
| `29` | `configs/x5_train993_shard1.json` | `9632732b586f13386ac2ff8dd1af5e372095c891f6fdbca5133701ad066c1f92` | `json_int_list` | `True` | `493` | `0` | `3242` | `stage_a_f_extraction_manifest.json:L430` |
| `30` | `results_s7_local/diag/d1_nll_stats.json` | `25cb1904855001e2114bf02d4018781f181697f8d9670bf2b35295bdc9ceff94` | `no_id_list` | `False` | `0` | `0` | `3242` | `stage_a_f_extraction_manifest.json:L441` |
| `31` | `results_s7_local/diag/d2_geometry.json` | `0d5db2f729f941d69c8bbc4fcf1dee599e457d296ca1f18d091c9603bc2f7245` | `no_id_list` | `False` | `0` | `0` | `3242` | `stage_a_f_extraction_manifest.json:L452` |
| `32` | `results_s7_local/g2v3/pilot_manifest_A.json` | `5d14bf58b77632dd7bff8b5e4ba07351059e8b6c0bd89b87a7652e84e37f3f91` | `no_id_list` | `False` | `0` | `0` | `3242` | `stage_a_f_extraction_manifest.json:L463` |
| `33` | `results_s7_local/g2v3/pilot_manifest_E.json` | `e1a7aa0271fdd3e200606305bc9c6db2d62c3cb10e65a1b331559c992ad1020c` | `no_id_list` | `False` | `0` | `0` | `3242` | `stage_a_f_extraction_manifest.json:L474` |
| `34` | `results_s7_local/g2v8_v2/summary_g2v8_v2_3seeds.json` | `f97e52a7db915c0ff2d3fd512298714e0141f22f19efc68c9e22e8e8b9c240bd` | `no_id_list` | `False` | `0` | `0` | `3242` | `stage_a_f_extraction_manifest.json:L485` |
| `35` | `results_s7_local/p5_inputs_heldout80.json` | `da74776af2f2fd087af528466178346bbe0c2db9974a650a16d4164a81021615` | `no_id_list` | `False` | `0` | `0` | `3242` | `stage_a_f_extraction_manifest.json:L496` |
| `36` | `results_s7_local/p5_inputs_heldout80_v2.json` | `53f227cc70d9f8d0f196b1efe97ea440a7c0e972e629ca306ec8310a2ac0edd0` | `no_id_list` | `False` | `0` | `0` | `3242` | `stage_a_f_extraction_manifest.json:L507` |
| `37` | `results_s7_local/p5_inputs_heldout80_v3.json` | `6b6f4c1fb2bfaae473bb5a5e9b7c887b3d88fb321da8e8458a11808756c0c5ec` | `no_id_list` | `False` | `0` | `0` | `3242` | `stage_a_f_extraction_manifest.json:L518` |
| `38` | `results_s7_local/p5_inputs_train1000.json` | `e5e21f9cc5a027a0352ffbe8e7f6e87dc469fed82c31fb39190e4bb202dbb138` | `no_id_list` | `False` | `0` | `0` | `3242` | `stage_a_f_extraction_manifest.json:L529` |
| `39` | `results_s7_local/p5_inputs_train1000_v2.json` | `10779a8a06254de588b02092e76192010ce32ed708354d243841a7ca6e1f588a` | `no_id_list` | `False` | `0` | `0` | `3242` | `stage_a_f_extraction_manifest.json:L540` |
| `40` | `results_s7_local/p5_inputs_train1000_v3.json` | `186d5b6cc6678b4df2e999919cc39b85d77b9b437dce10da5c553841d3bea1f1` | `no_id_list` | `False` | `0` | `0` | `3242` | `stage_a_f_extraction_manifest.json:L551` |
| `41` | `data/s5_items_400.json` | `d5927a3e04eae0d3a934075752a7119f4a4480c4b423e2c2e7f2c4367ec3f57a` | `dict_keys:canonical_20_indices+train_indices+heldout_indices` | `True` | `420` | `0` | `3242` | `stage_a_f_extraction_manifest.json:L562` |

### 2.3 적격성 검사 사유별 제외 수 표 (`EXE-261106-54R` §2.3)
| 제외 사유 (`reason`) | 후보 `1,758`문항 내 제외 수 | 근거 파일 및 줄 번호 |
| :--- | :--- | :--- |
| `empty_prompt_text` | `0` | `stage_a_f_extraction_manifest.json:L60` |
| `empty_solution_text` | `0` | `stage_a_f_extraction_manifest.json:L61` |
| `no_gold_box_grader_extract_boxed` | `0` | `stage_a_f_extraction_manifest.json:L62` |
| `malformed_boxed_strict` | `0` | `stage_a_f_extraction_manifest.json:L63` |
| `ao2_ineligible` | `0` | `stage_a_f_extraction_manifest.json:L64` |
| `sol1_eval_ineligible` | `0` | `stage_a_f_extraction_manifest.json:L65` |
| **(참고) 원천 `5,000`문항 전체 내 `_extract_boxed(solution) is None`** | `2` (`[888, 1011]`, 모두 §2.2에서 기제외됨) | `stage_a_f_extraction_manifest.json:L54-L58` |
| **(진단 참고) 풀이 본문 내 `\boxed{...}` 등장 횟수 > 1 (마지막 `\boxed{}` 추출 대상)** | `32` (적격 유지, `train992`·`dev600`과 동일 규칙) | `stage_a_f_extraction_manifest.json:L78` |

---

## 3. 불일치·결함 목록(파일, 줄, 재현 조건)
- 단계 A 추출 및 제외 검증 과정에서 코드·데이터 불일치 `0`건.
- **과거 노출 이력 참고 보고 (Codex `e37d2ec` §3.3 응답)**: `EXE-261106-54R` §2.2의 로컬 `configs/*.json` 및 `results_s7/*.json` 제외 규칙을 적용하면 `g2v2_exclude.json` (`2,242`) + `g2v2_fresh1000.json` (`1,000`) = `3,242`문항이 제외되고 `1,758`문항이 남는다(`PREREG-CTSV2-20261029.md:L20`의 "미사용 1,758 개 존재"와 일치). 이 `1,758`문항은 `s7_train_993`, `p6_item_order.json` (`dev600`), `enc31.pt`, `zstar31.pt` 및 모든 X-계열·Step 3·Step 3S 실험에서 사용된 적이 없다(`0`건). 다만 과거 구 파이프라인 보고서 `shared/reports/RESULT-G2v4-confirm.md:L5` 및 `scripts/g2v4_select_fresh_v2.py:L27-L51`을 교차 확인한 결과, 2026-10-12 구 M7 평가(`G2v4 confirm`)에서 서버 전용 파일 `configs/g2v4b_fresh.json`이 동일 여집합 `1,758`문항을 1회 평가한 이력이 존재함을 투명하게 기록한다.

---

## 4. 하지 못한 것과 이유
- 단계 B (`encF.pt`, `zstarF.pt` 25문항 재현 검사 및 `F` 1,200문항 생성) 및 단계 C (`F` 위에서 Arm B 3시드 평가): 지시서 §6 ("A 끝: 기다리는가 = 아니오. 곧바로 B를 시작한다")에 따라 본 단계 A 패키지를 푸시한 즉시 단계 B 재현 검사 및 생성으로 진입함.

---

## 5. 재현 명령
```powershell
python D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-1-STAGE-A-F-EXTRACT\stage_a_extract_f.py
python D:\AI\CTS_file\INBOX\20261106-AG-exe54r-STATUS-1-STAGE-A-F-EXTRACT\cite_exe54r_status1_stage_a.py
```

---

## 6. 산출물 SHA256
| 파일명 | SHA256 |
| :--- | :--- |
| `F_ids.json` | `5ef0cb9fdc4eaacc2086f397b2371f725dc477d1e509489162ecb12868cb0f21` |
| `stage_a_extract_f.py` | `4bcba0673105f9fec5bd79d4f869edc3beed3b7695f535c653c7551f6eeb891f` |
| `stage_a_f_extraction_manifest.json` | `0fd872d987d479a7d068e1ff469f41ece93a120fbb003e6f4568663a80855ce1` |

---

## 7. 의견(판정 아님)
- 판정 어휘를 사용하지 않으며, 지시서 §6에 따라 대기 없이 단계 B (`dev600` 앞 25문항 `E`/`Z` 재현 검사)를 즉시 실행한다.
