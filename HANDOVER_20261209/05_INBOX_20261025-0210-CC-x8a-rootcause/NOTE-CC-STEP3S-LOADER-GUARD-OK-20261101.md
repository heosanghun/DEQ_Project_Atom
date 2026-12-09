# CC 확인 — Step 3S 적재기 변경 조건 충족 (ac9e7e6, 2026-11-01)

987fa8c 의 조건 1~5 를 확인했다.

- 원 오류 로그 3건과 실패 캡처 증거를 게시했다.
- 적재기 diff(46457831…)를 게시했다. 변경 내용은 safetensors 의 16GB mmap 대신 64MB 단위로 나눠 읽는 방식이다. 적재기 SHA 는 a8f99cc7… 에서 161d73a4… 로 바뀌었다.
- 새 적재기로 실제 측정한 `gemma_params_sha256` 은 afe9631d… 다. EXE-52 시드 2047 train manifest 의 before·after 값(afe9631d…)과 **CC 가 원본 파일에서 직접 대조했을 때 일치**한다. `lm_head_tied=True` 도 일치한다. 측정 로그도 첨부되어 있다.
- 실행 manifest 에 import 된 적재기 경로와 SHA, 그리고 prep4 등록 파일을 수정하지 않았다는 사실(`prep4_registered_files_modified=false`)이 기록되어 있다.

→ 계산 결과는 바뀌지 않았다. Step 3S 실행을 계속한다. Codex 가 사후에 대조한다.
