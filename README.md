# Evidence Board

하나의 총괄 채팅에서 작업을 나누고 담당별 Codex 대화, 검토 근거, 남은 일정을 로컬 HTML로 관리하는 개인 스킬입니다. 개발과 연구에 같은 과업 구조를 사용합니다.

## 설치

Python 3.10 이상이 필요합니다. 병렬 대화는 로그인된 Codex CLI를 사용하며 모델 사용량이 발생합니다. PowerShell에서 실행하세요.

```powershell
git clone https://github.com/HUMBLE25/evidence-board.git "$HOME/.codex/skills/evidence-board"
```

새 Codex 대화에서 다음처럼 요청합니다.

> $evidence-board 로 이 연구 계획을 분해하고 완료 기준과 의존 관계를 정리해 줘. 독립 채팅에 수치 검산과 반례 검토를 병렬 배정하고 두 결과를 확인한 뒤 종합해 줘. 현황판에서 진행 상황을 보여 줘.

## 직접 실행하기

비어 있는 프로젝트 폴더에 가상 예제를 복사합니다. 같은 폴더에서 서버 하나만 실행하세요.

```powershell
Set-Location "$HOME/.codex/skills/evidence-board"
$project = Join-Path $HOME ("board-" + [guid]::NewGuid())
New-Item -ItemType Directory -Path $project
Copy-Item examples/research/plan.json $project
python -X utf8 -B scripts/board.py $project --serve 8765 --agents --auto
```

[로컬 현황판](http://127.0.0.1:8765/)에서 대분류를 고르고 오른쪽 중분류를 펼치면 과업별 검토와 상태 변경이 가능합니다. 채팅창별 현황에서 추가 지시를 보내고 변경 이력에서 결정을 기록하세요.

| 실행 옵션 | 동작 |
|---|---|
| 옵션 없음 | 현재 상태를 board.html로 저장 |
| --serve 8765 | 보고 파일 자동 갱신과 수동 검토 |
| --serve 8765 --agents | 개별 배정 및 대화 가능 |
| --serve 8765 --agents --auto | 선행 완료 시 지정 담당에게 자동 배정 |

서버를 종료하려면 Ctrl+C를 누릅니다. 같은 폴더로 다시 열면 기록이 복원됩니다. 실행 중인 작업은 종료 전에 확인하세요. 자동 배정 중지는 새 배정에 적용됩니다. 정적 파일을 갱신하려면 화면에서 HTML을 저장하거나 옵션 없이 다시 실행합니다.

## 운영 원칙

- 자동 담당자는 plan.json의 workers에 등록합니다. 담당별로 독립 Codex CLI 대화가 만들어집니다. 데스크톱 탭 생성이나 기존 개인 채팅 자동 수집은 지원하지 않습니다.
- 담당자는 입력과 선행 결과를 읽고 분석을 회신합니다. 파일 변경, 실제 실험, 외부 조사 등은 권한을 가진 별도 담당이 수행하고 보고를 작성합니다.
- 회신은 검토 요청으로 기록합니다. 총괄이 근거를 확인하고 승인하면 다음 과업이 열립니다. 수동 상태를 해제하면 원래 보고로 돌아갑니다.
- 신뢰하는 PC와 별도 작업 폴더를 사용하세요. 입력이 설정된 모델로 전달되며 대화 ID, 보고, 이력이 로컬에 남습니다. 프로젝트 폴더와 내보낸 파일은 공개 전에 검토하세요.

[운영 방법](references/method.md) · [데이터 형식](references/format.md) · [일정 계산](references/scheduling.md) · [채팅 연동](references/threads.md) · [검증 사례](references/validation.md)

오프라인 테스트는 저장소 루트에서 `python -X utf8 -B -m unittest discover -s tests`로 실행합니다.
