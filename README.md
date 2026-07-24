# 타대학 리서치 에이전트

주제를 주면 **조사원들(서브 에이전트)**이 각 기관 사이트를 직접 방문해 병렬로 조사하고,
**편집장**이 결과를 종합해 사용자와 상의하며 **보고서 목차·스토리라인**을 확정하는 리서치 팀입니다.

> 설정 중 기본 주제: **타대학 장학 제도**
> (한글 HWP/HWPX 보고서로 내보내는 작업은 **다음 단계**이며 별도 세션에서 진행합니다.)

## 한 번에 실행

```
/research 타대학 장학 제도
```

인자를 비우면 기본 주제(타대학 장학 제도)로 실행됩니다. 이 한 명령이 아래 전 과정을 수행합니다:
조사원 5인 **병렬 조사** → 각자 md 저장 → 결과 검증 → 편집장 종합 초안 → **사용자와 목차·스토리라인 확정** → 최종본 저장.

## 구성원 (서브 에이전트 · `.claude/agents/`)

| 역할 | 파일 | 담당 | 출력 |
|---|---|---|---|
| 정책 조사원 | `policy-researcher.md` | 교육부·한국장학재단 정책/공고 | `research/01_정책_교육부-한국장학재단.md` |
| 타대학 조사원(거점국립대) | `univ-national.md` | 주요 거점국립대 교내 장학 | `research/02_타대학_거점국립대.md` |
| 타대학 조사원(주요사립대) | `univ-private.md` | 국내 주요 사립대 교내 장학 | `research/03_타대학_주요사립대.md` |
| 타대학 조사원(특수대학) | `univ-special.md` | 과기원·교대·예술·사관 등 | `research/04_타대학_특수대학.md` |
| 공시 조사원 | `disclosure-researcher.md` | 대학알리미 장학 지표 | `research/05_공시_대학알리미.md` |
| 편집장 | `editor-in-chief.md` | 5개 결과 종합·목차/스토리라인 초안 | `report/편집장_종합초안.md` |

- 조사원 5인은 **순차가 아니라 동시에** 실행됩니다.
- 각 조사원은 **자기 브라우저 세션**(`policy`/`natl`/`priv`/`special`/`disclosure`)을 써서 충돌하지 않습니다.
- 리서치 시간은 각 **15분**으로 제한(각 에이전트가 자율 준수 — Agent 툴은 벽시계 강제 종료를 지원하지 않으므로 지연 시 부분 결과로 진행).

## 편집장과 사용자 협의 (중요)
편집장은 목차·스토리라인을 **혼자 확정하지 않습니다.** 다음 **세 축**을 초안으로 정리해 오면, 오케스트레이터가 사용자와 대화로 확정합니다:
1. **언급할 점** — 보고서에 담을 핵심 포인트
2. **언급하되 가릴 점** — 민감·오해소지 정보의 톤다운/각주 처리
3. **이야기 순서** — 스토리라인/목차 순서

확정본: `report/목차-스토리라인.md`

## 브라우저 도구 (agent-browser)
- 전역(유저 스코프) 설치됨: CLI `agent-browser`(npm 전역) + Chrome for Testing + 스킬 `~/.claude/skills/agent-browser`.
- 조사원은 각 기관 사이트에 **직접 접속**해 수집하며, 실패 시 WebSearch/WebFetch로 폴백(공식 도메인 자료만 인정).
- **호출 패턴(중요):** Node 설치 직후 시작된 세션은 PATH가 낡아 CLI가 안 잡힐 수 있어, 각 조사원은 bash 첫 줄에서 PATH를 설정하고, 데몬을 처음 띄우는 첫 명령은 **출력을 파일로 리다이렉트**해 워밍업한 뒤(안 하면 포그라운드가 멈춤) 이후 명령을 포그라운드로 실행합니다. 자세한 규칙은 각 에이전트 파일 참조.

```bash
export PATH="/c/Program Files/nodejs:/c/Users/user/AppData/Roaming/npm:$PATH"
agent-browser --session <이름> open "about:blank" > "/tmp/ab-<이름>.log" 2>&1   # 워밍업(리다이렉트 필수)
agent-browser --session <이름> read "<URL>"                                      # 이후는 포그라운드
```

## 폴더 구조
```
.claude/agents/      6개 서브 에이전트 정의
.claude/commands/    research.md  (= /research)
research/            조사원별 수집 결과 md (5개)
report/              편집장 종합 초안 + 확정 목차·스토리라인
README.md            이 문서
```

## 감사 루프 · HWPX 출력 (확장)
- **감사 담당 [`auditor`](.claude/agents/auditor.md)** 가 보고서를 검토(`검토의견_vN.md`)하고 **편집장**이 반영해 다음 버전(`보고서_v(N+1).md`)을 쓰는 **개정 루프**를 [/audit-loop](.claude/commands/audit-loop.md)로 돌립니다. 멈춤 조건 기본값은 **3회 왕복**(정의: `auditor.md`).
- **HWPX 출력은 프로젝트 내 스킬 [`hwpx-plan-report`](.claude/skills/hwpx-plan-report)** 를 사용합니다(부산대 공식 「추진계획」 서식, `builder.py` placeholder 치환). 보고서 유형이 추진계획과 다르면 장 제목·표를 재배치해 골격에 매핑합니다.

## 주의
- HWPX 스킬(`hwpx-plan-report`)은 **읽기 전용으로 사용**하며 템플릿·빌더 파일 자체는 수정하지 않습니다.
- 회차별 산출물(보고서·검토의견)은 별도 파일로 남기고 **회차마다 GitHub에 푸시**합니다.
