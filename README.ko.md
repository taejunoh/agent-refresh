# Agent Refresh

기존 Codex 대화에서 최신 지침을 확인하고 저장된 모델 설정과 세션에서 실제 확인할 수 있는 값을 비교합니다. 활성 모델을 바꾸거나 실행 중인 작업자를 재시작하지 않습니다.

## GitHub에서 설치하기

설치 전 [스킬 지침](plugins/agent-refresh/skills/agent-refresh/SKILL.md)과 [설정 판독기](plugins/agent-refresh/skills/agent-refresh/scripts/read_settings.py)를 확인하세요.

```sh
codex plugin marketplace add taejunoh/agent-refresh
codex plugin add agent-refresh@taejunoh-plugins
```

스킬 선택기에서 이 플러그인의 **Agent Refresh** 항목을 선택하세요. 이름이 같은 개인용 스킬은 덮어쓰지 마세요.

| 호출 | 동작 |
| --- | --- |
| `$agent-refresh` | 적용 가능한 지침을 갱신하고 보고 후 종료 |
| `$agent-refresh check` | 읽기 전용 점검 |
| `$agent-refresh diff` | 현재 대화에서 확인했던 이전 값과의 차이 보고 |
| `$agent-refresh resume` | 점검 후 승인된 미완료 작업만 조건부 재개 |

승인 대기, 중지, 실행 중인 작업은 그대로 보존합니다. 재개한 기존 작업에는 이미 허용한 편집이 포함될 수 있습니다. 확실한 증거가 없으면 미확인으로 표시합니다.

로컬 실행이 필요합니다. 설정 파일 판독은 macOS 또는 Linux와 Python 3.11 이상이 필요합니다. 지원하지 않는 환경에서는 호스트가 제공하는 정보만 확인합니다. 프로필, 참조 파일, 인식하지 못한 모델명은 일부만 확인될 수 있습니다.

[개인정보 안내](PRIVACY.md) · [문의](https://github.com/taejunoh/agent-refresh/issues)
