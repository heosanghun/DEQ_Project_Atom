# CC 부기 — 회사 PC AGENTS.md EXE-55 예외 부기 원문 (코덱스 cf2cb11 요청, 2026-11-09)

- 변경 전 SHA256 (STATUS-0 §4 인용): `14afc4dff28fe3da5a1ece9f2ac69a09f47c22918f85c6ecb417b7dae13b7fb1`
- 변경 후 SHA256: `08de870b77c291631802e11faffc1e27386c4cce6af0f68dc8a9faf22a4ae116`
- 변경 내용: 파일 끝에 아래 부기만 추가함(기존 줄 수정 없음). 전체 변경 후 파일 사본: `AGENTS_md_after_exe55_addendum_20261109.md`

```markdown
### 부기 2026-11-09 — 규칙 1·6 예외 (EXE-55 한정, CC 결정 = Principal 위임)
- 근거: Principal 원문(2026-11-06 CC 채팅) "앞으로 모든 결정은 당신이 해줘. 이에 모든 권한을 부여해 드립니다." → CTS_file `INBOX/20261025-0210-CC-x8a-rootcause/NOTE-CC-PRINCIPAL-FULL-DELEGATION-20261106.md`(CC 결정 문서는 Principal 결정과 같은 효력).
- 범위: `EXE-261109-55-SELF-TARGET-STEP3T.md` 단계 1~3(train993 순정 생성 1회, R·P_const 3시드 학습, dev600 평가)과 서버 Linux CPU 정본 채점에만 적용. 결정 문서: 같은 폴더 `DECISION-CC-EXE55-STAGE0-ACCEPT-GPU-GO-20261109.md`.
- 장치: 서버 GPU 우선(`shared/cts_ssh.py` 규약, `GPU_CLAIMS.md` 등록, UUID 지정, GPU 0·2·4와 HRM_repro 금지, 삭제·kill 금지). 서버 GPU가 비어 있지 않을 때만 회사 PC RTX 4090. 데이터는 train993·dev600만, 봉인 시험·F·5,000 파일 잔여 문항은 열지 않는다. 규칙 2·3·5·8은 그대로. 코덱스(이 파일의 대상)는 이 예외로도 서버 접속·GPU 실행을 하지 않는다 — 감사만 한다.
```
