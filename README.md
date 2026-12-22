<p align="center"><img src="docs/mark.svg" width="68" alt="Evidence Board"></p>

# Evidence Board · 여러 채팅의 일을 한눈에

**“한 채팅은 코드를 고치고, 다른 채팅은 공식 문서를 찾아줘. 둘 다 끝나면 수정된 코드를 다시 확인해 줘.”**

이런 일을 Codex에 맡길 때 쓰는 개인 스킬입니다. 담당마다 독립된 대화를 열고 진행 상황을 한 화면에 모읍니다. 총괄이 결과를 확인하면 다음 담당이 일을 시작합니다.

[화면 체험](#tour) · [설치](#install) · [첫 실행](#start) · [실제 병렬 작업](#parallel) · [내 프로젝트](#project) · [문제 해결](#help)

<a id="tour"></a>
## 1. 화면 먼저 보기

<p align="center"><img src="docs/demo.gif" width="100%" alt="개발과 외부 조사가 동시에 시작되고, 두 과업을 검토한 뒤 읽기 전용 재검토를 거쳐 완료되는 시연"></p>

[정지 화면](docs/preview.png) · [GIF 크게 보기](docs/demo.gif) · [직접 눌러 볼 HTML 다운로드](https://raw.githubusercontent.com/HUMBLE25/evidence-board/main/docs/demo.html)

시연용 화면입니다. HTML 링크에서 소스가 보이면 **Ctrl+S**로 `demo.html`을 저장한 뒤 브라우저에서 여세요. 왼쪽에서 **재검토**를 누르고 오른쪽의 **수정본 재검토**를 펼치면 담당, 선행 과업, 실행 권한, 결과가 보입니다. 저장본은 읽기 전용입니다.

<a id="install"></a>
## 2. 설치하기

Windows PowerShell 기준입니다. [Python 3.10 이상](https://www.python.org/downloads/)과 [Git](https://git-scm.com/downloads)이 필요합니다. 먼저 아래 두 명령이 버전을 출력하는지 확인하세요.

```powershell
python --version
git --version
```

아래 명령을 한 번 실행하면 개인 스킬 폴더에 설치됩니다.

```powershell
git clone https://github.com/HUMBLE25/evidence-board.git "$HOME/.codex/skills/evidence-board"
```

<a id="start"></a>
## 3. 첫 현황판 열기

```powershell
Set-Location "$HOME/.codex/skills/evidence-board"
python -X utf8 -B scripts/try_board.py preview
```

1. 터미널을 켜 둔 채 [내 PC의 현황판](http://127.0.0.1:8765/)을 엽니다.
2. **작업 흐름 → 예비 분석 → 효과 추정**을 눌러 첫 과업을 확인합니다.
3. **변경 이력 · 결정**에서 판단 기준을 하나 기록하고 새로고침해 보세요.
4. 터미널에서 **Ctrl+C**를 눌러 종료합니다. 화면에 출력된 `Project` 경로에 기록이 남습니다.

이 단계는 모델을 호출하지 않습니다. 아래 실습은 로그인된 Codex CLI를 사용하며 계정 사용량이 발생합니다.

<a id="parallel"></a>
## 4. 채팅 두 개에 실제 작업 맡기기

[Codex CLI](https://developers.openai.com/codex/cli/)를 설치하고 `codex login status`로 확인하세요. 로그인하지 않았다면 `codex login`을 실행하세요.

```powershell
Set-Location "$HOME/.codex/skills/evidence-board"
python -X utf8 -B scripts/try_board.py permissions
```

[현황판](http://127.0.0.1:8765/)을 다시 열고 **채팅창별 현황**을 확인하세요. 매번 새 연습 폴더가 만들어집니다.

| 순서 | 담당이 하는 일 | 내가 확인할 것 |
|---|---|---|
| A1 · 개발 | 예제 파일을 읽고 잘못된 평균 계산식을 수정합니다. | `project` 폴더 바로 위의 `average.py`에서 합계를 개수로 나누는지 봅니다. |
| B1 · 조사 | A1과 동시에 웹에서 공식 문서를 찾습니다. | [Python 문서](https://docs.python.org/3/library/statistics.html#statistics.mean)와 회신의 예외 이름을 비교합니다. |
| C1 · 재검토 | 두 결과가 승인되면 새 읽기 전용 대화로 수정본을 확인합니다. | 2, 4, 9의 평균이 5인지, 예외 타입 차이를 짚었는지 확인합니다. |

**승인 방법**은 작업 흐름에서 각 과업을 펼쳐 보고를 읽고, 상태를 **완료**로 선택한 뒤 **상태 저장**을 누르는 것입니다. 두 건을 모두 승인하면 C1이 자동으로 시작됩니다. C1도 검토해 승인하면 100%가 됩니다. 이 수치는 검토가 끝난 과업의 비율입니다.

<details>
<summary>연구 과제로 연습하기</summary>

이전 서버를 Ctrl+C로 종료한 뒤 다음 명령을 실행합니다.

```powershell
python -X utf8 -B scripts/try_board.py research
```

가상 자료 여섯 쌍을 수치분석과 방법검토 담당이 나눠 봅니다. 두 결과를 승인하면 종합 담당이 평균 차이와 반례를 검토합니다. 새 표본 수집은 사람이 수행하도록 남겨 둡니다. [실험 결과와 판정 기준](references/validation.md)

</details>

<a id="project"></a>
## 5. 내 프로젝트에 사용하기

새 Codex 채팅에 아래 내용을 붙여 넣고 마지막 줄에 목표를 적으세요.

```text
$evidence-board 로 내 프로젝트를 관리해 줘.
할 일을 중복 없이 나누고, 동시에 진행할 일과 먼저 끝내야 하는 일을 구분해 줘.
각 과업에 담당과 완료 기준을 정하고 실시간 현황판을 열어 줘.
허용한 파일과 조사 범위 안에서 독립 채팅에 배정해 줘.
총괄이 결과를 검토하고 다음 일을 이어가 줘.

목표와 기한, 수정해도 되는 파일, 외부 검색이 가능한 주제는 다음과 같아.
```

| 권한 | 할 수 있는 일 |
|---|---|
| `text` 기본 | 전달받은 자료 분석과 동료 메시지 |
| `read` | 허용된 파일 읽기 |
| `edit` | 허용된 기존 파일을 읽고 수정 |
| `web` | 공개 웹 검색과 출처 확인 |

[권한 설정 예시](references/permissions.md) · [과업 작성법](references/format.md) · [작업량과 일정](references/scheduling.md) · [대화 연결](references/threads.md) · [운영 방법](references/method.md)

> **공유 전 확인** · 파일 내용과 지시는 설정된 모델에 전달됩니다. 검색어에는 공개 정보만 쓰세요. 로컬 기록, JSON과 HTML에 입력·회신·대화 ID가 포함될 수 있습니다. 신뢰하는 PC에서 작업하고 공개 전 내용을 확인하세요.

<a id="help"></a>
## 6. 자주 막히는 곳

<details>
<summary>종료한 프로젝트를 다시 열려면?</summary>

`try_board.py`는 매번 새 예제를 만듭니다. 기존 기록은 다음 명령의 경로를 처음 출력된 Project 경로로 바꿔 다시 엽니다.

```powershell
Set-Location "$HOME/.codex/skills/evidence-board"
python -X utf8 -B scripts/board.py "프로젝트 경로" --serve 8765
```

개별 채팅 배정은 `--agents`, 자동 배정은 `--agents --auto`를 추가합니다. 권한 과업에는 검토한 `--grants` 파일도 지정하세요. 편집 중이던 화면은 새로고침합니다.

</details>

<details>
<summary>화면이 열리지 않거나 채팅이 시작되지 않아요.</summary>

- 포트가 사용 중이면 실행 명령 끝에 `--port 8766`을 붙이고 http://127.0.0.1:8766/ 을 여세요.
- 저장한 HTML을 열었다면 터미널에 표시된 로컬 주소로 접속하세요.
- 선행 대기는 앞 과업의 완료 여부를, 권한 미승인은 담당과 권한 설정을 확인하세요.
- 독립 대화는 현황판에서 확인합니다. 데스크톱 앱의 새 탭은 자동으로 열리지 않습니다.
- 도구가 지원되지 않으면 차단 사유를 확인하세요. 실측 환경은 Windows와 Codex CLI 0.177.4입니다.

</details>

<details>
<summary>업데이트와 오프라인 테스트</summary>

```powershell
Set-Location "$HOME/.codex/skills/evidence-board"
git pull --ff-only
python -X utf8 -B -m unittest discover -s tests
```

</details>
