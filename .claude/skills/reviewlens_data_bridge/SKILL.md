# ReviewLens Data Bridge — Theme Summarizer Prompt

> Phase 0 도구 `tools/data_bridge.py`가 사용하는 LLM 프롬프트 관리.

## 목적

테마별 리뷰 클러스터를 Gemini API에 전달하여 **인사이트 + evidence_quotes 3개**를 통합 생성한다.

## 프롬프트 위치

```
.claude/skills/reviewlens_data_bridge/assets/theme_summarizer.txt
```

`data_bridge.py`가 모듈 로드 시 이 파일을 읽어 `_THEME_SUMMARIZER_PROMPT`로 사용한다.

## 템플릿 변수

| 변수 | 설명 | 주입 시점 |
| --- | --- | --- |
| `{theme}` | 분석 대상 테마 이름 (e.g., "Battery Life") | `get_theme_insights_from_llm()` 호출 시 |
| `{reviews}` | helpful 순 정렬된 리뷰 텍스트 블록 | 동일 |
| `{trending_context}` | 최근 급상승 테마일 경우 추가 컨텍스트, 아닐 경우 빈 문자열 | 동일 |

## 출력 JSON 스키마

```json
{
  "root_cause": "테마 발생의 핵심 기술적/행동적 원인",
  "affected_user_profile": "가장 영향받는 사용자 유형",
  "temporal_pattern": "이슈 발생 시점 패턴",
  "purchase_guidance": "잠재 구매자를 위한 직접적 조언",
  "evidence_quotes": [
    {
      "review_id": "원본 review_id 그대로",
      "text": "원문 그대로 복사 (paraphrase 금지)",
      "is_humorous": false
    }
  ]
}
```

## 수정 시 주의사항

1. **`{{`, `}}`는 Python `.format()` 이스케이프** — JSON 출력 구조의 리터럴 중괄호. 제거하면 `KeyError` 발생.
2. **evidence_quotes는 정확히 3개** — LLM에 3개를 요구하며, 후처리에서 hallucination review_id를 필터링.
3. **`is_humorous` 태깅** — quote-level에서만 존재 (block-level 금지, CLAUDE.md §4 참조).
4. **영어 리뷰만 선택** — 다국어 리뷰가 섞여 있어도 English only 제약.
