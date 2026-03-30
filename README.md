# ReviewLens

> **"The data speaks. I deliver."**
>
> 수백 개의 아마존 리뷰를 분석하여 데이터 기반 제품 리뷰 영상의 **나레이션, 스크립트, B-roll 에셋**을 자동 생산하는 AI 쇼러너 파이프라인.

---

## 프로젝트 역할과 범위

이 프로젝트는 **영상을 직접 렌더링하지 않는다.**

| 이 프로젝트 | 외부 프로젝트 |
|------------|--------------|
| 데이터 분석 → 대본 → 나레이션 오디오 → B-roll 에셋 매핑 | 별도 Remotion 렌더링 프로젝트 → 최종 MP4 |

파이프라인의 최종 출력물은 `datas/script_with_media.json`이며, 이 파일과 함께 `datas/` 디렉토리 전체를 외부 Remotion 프로젝트에 넘기는 것으로 이 프로젝트의 역할이 끝난다.

```
[one_product/] → Phase 0 → Phase 1 → Phase 2 → Phase 3 → [datas/] → Remotion → MP4
  원시 데이터    데이터흡수  대본작성   나레이션   에셋매핑   완성패키지
```

---

## 환경 요구사항

| 항목 | 요구 |
|------|------|
| Python | 3.10+ |
| 핵심 의존성 | `google-genai`, `pandas`, `pydantic` (`pip install -r requirements.txt`) |
| API 키 | `GOOGLE_API_KEY` 환경 변수 (Gemini API) |
| 플랫폼 | Windows 11 (bash 셸 사용) |

---

## 디렉토리 구조

```
long_script/
│
├── one_product/                    # 원시 입력 데이터 (사용자가 직접 구성)
│   ├── product.json                # 제품 메타데이터 (이름, ASIN, 가격 등)
│   ├── cleaned_reviews.csv         # 전처리된 리뷰 데이터 (필수 컬럼: review_id, comment)
│   ├── movies/                     # 원본 영상 에셋 (B-roll 후보)
│   └── photos/                     # 원본 사진 에셋 (리뷰어 사진, 제품 사진)
│
├── datas/                          # 파이프라인 산출물 (자동 생성)
│   ├── mapped_data.json            # [Phase 0] 구조화된 리뷰 데이터
│   ├── theme_analysis.json         # [Phase 0] 테마별 감정 분석 결과
│   ├── buying_guide_extracted.csv  # [Phase 0] 테마별 상세 분석 데이터 (CSV)
│   ├── media_index.json            # [Phase 0] 미디어 에셋 메타데이터 인덱스
│   ├── summary.json                # [Phase 0] 제품 종합 요약 (별점 분포, 핵심 통계)
│   ├── scene_outline.json          # [Phase 1-A] Architect 씬 구조 설계
│   ├── draft_script.json           # [Phase 1-A] Writer 초안
│   ├── script_output.json          # [Phase 1-B] Editor 교정 완료 대본
│   ├── narration_audio/            # [Phase 2] 블록별 TTS 오디오
│   │   ├── manifest.json           # 블록별 오디오 메타 (경로 + actual_duration_sec)
│   │   └── *.wav                   # 블록별 나레이션 파일
│   ├── word_timestamps.json        # [Phase 2] 단어별 타임스탬프
│   ├── final_script_with_narration.json  # [Phase 2] 타임스탬프 병합 대본
│   ├── script_with_media.json      # [Phase 3] 최종 출력물 (B-roll 매핑 완료)
│   └── generated_media/            # [Phase 3] AI 생성 미디어 에셋
│       ├── images/                 # Imagen으로 생성된 이미지
│       └── videos/                 # Veo로 생성된 영상
│
├── tools/                          # Python CLI 도구
│   ├── config.py                   # 공유 설정 (모델 ID, 경로, 상수)
│   ├── absa.py                     # 리뷰 감정 분석 (ABSA)
│   ├── media_indexer.py            # 미디어 에셋 비전 분석 + 인덱싱
│   ├── data_bridge.py              # JSON 통합 + 요약 생성
│   ├── filter_summary.py           # summary.json Agent별 필터링 (토큰 비용 최적화)
│   ├── filter_data.py              # 특정 테마 리뷰 필터링 (보조 도구)
│   ├── check_quotes.py             # summary.json 인용구 품질 진단
│   ├── tts_synthesize.py           # Gemini TTS 나레이션 생성
│   ├── word_align.py               # 오디오-텍스트 타임스탬프 정렬
│   ├── broll_mapper.py             # B-roll 에셋 자동 매핑
│   ├── gen_media.py                # AI 이미지/영상 생성 (Imagen/Veo)
│   ├── run_full_pipeline.py        # Phase 2~3-1 자동 실행 (subprocess + manifest 빌드)
│   ├── runner_phase2_tts.py        # Phase 2 자동 실행 (직접 import 방식)
│   └── audio_evaluator.py          # [Phase 2] TTS 오디오 품질 평가 (tag misfire, 음질 검사)
│
├── tmp/                            # 임시 파일 (TTS 프롬프트, 필터링 결과 등)
│   ├── tts_system.txt              # TTS 공통 시스템 프롬프트 (Step 0에서 생성)
│   ├── tts_prompt_*.txt            # 블록별 TTS 프롬프트 (Step 1에서 생성)
│   └── flat_text_flags.json        # [Phase 2 피드백] 나레이션 음성 최적화 불가 플래그
│
├── .gitignore                      # Git 제외 규칙
├── requirements.txt                # Python 의존성
│
└── .claude/                        # AI 에이전트 설정
    ├── skills/                     # 에이전트 역할별 스킬 문서
    │   ├── reviewlens_architect_agent/  # Architect Agent (구조 설계)
    │   ├── reviewlens_writer_agent/     # Writer Agent (대본 작성)
    │   ├── reviewlens_data_validator/   # Data Validator (팩트 체크)
    │   ├── reviewlens_tone_editor/      # Tone Editor (톤앤매너, 유머 조율)
    │   ├── reviewlens_visual_producer/  # Visual Producer (비주얼 기획 확장)
    │   ├── reviewlens_final_assembler/  # Final Assembler (크로스 일관성 검수)
    │   ├── reviewlens_head_writer/      # Head Writer (홀리스틱 스크립트 폴리시)
    │   ├── reviewlens_narration_agent/  # Narration Agent (TTS 프롬프트 작성)
    │   ├── reviewlens_broll_agent/      # B-roll Agent (B-roll 매핑 및 생성)
    │   └── reviewlens_data_bridge/      # Data Bridge (summary.json Agent별 필터링)
    └── commands/                   # 슬래시 커맨드 실행 절차
        ├── generate_review_video.md     # 전체 파이프라인 자동화
        ├── phase0_data.md               # Phase 0
        ├── phase1_write.md              # Phase 1-A (설계 및 작성)
        ├── phase1_review.md             # Phase 1-B (검토 및 파일 저장)
        ├── phase2_narration.md          # Phase 2
        └── phase3_broll.md              # Phase 3
```

---

## 전체 파이프라인 흐름

### 빠른 시작

```
/generate_review_video
```

Phase 0 → 1 → 2 → 3을 자동으로 순서대로 실행한다.

### Phase별 개별 실행

```
/phase0_data          # 데이터 흡수
/phase1_write         # 대본 초안 (Architect → Writer)
/phase1_review        # 대본 검수 — 반드시 새 세션에서 실행
/phase2_narration     # TTS 나레이션 + 타임스탬프
/phase3_broll         # B-roll 매핑 + AI 미디어 생성
```

---

## Phase별 상세 명세

---

### Phase 0 — 데이터 흡수

| 항목 | 내용 |
|------|------|
| **슬래시 커맨드** | `/phase0_data` |
| **입력 조건** | `one_product/cleaned_reviews.csv`, `product.json`, `movies/` 또는 `photos/` |
| **완료 마커** | `datas/mapped_data.json`, `datas/summary.json` |

#### 실행 스크립트 및 역할

```bash
# 1. 리뷰 감정 클러스터링 (Aspect-Based Sentiment Analysis)
python tools/absa.py --input-dir one_product/ --output-dir datas/
```

- CSV 리뷰 데이터를 읽어 테마별(배터리, 내구성 등) 긍정/부정 감정을 분류, 집계한다.
- **특징**: 추출된 **모든(raw)** 인용구를 `theme_analysis.json`에 담는다.
- 출력: `datas/theme_analysis.json`, `datas/buying_guide_extracted.csv`

```bash
# 2. 미디어 에셋 비전 분석 + 인덱싱
python tools/media_indexer.py --input-dir one_product/ --output-dir datas/
```

- `one_product/movies/`, `one_product/photos/`의 모든 파일을 Gemini Vision으로 분석한다.
- 각 파일의 내용 설명, 감정 태그, 키워드를 추출하여 B-roll 매핑에 사용할 인덱스를 생성한다.
- 출력: `datas/media_index.json`

```bash
# 3. 데이터 통합 브리지 (모든 분석 결과를 단일 JSON으로 통합)
python tools/data_bridge.py --input-dir one_product/ --output-dir datas/
```

- ABSA 결과, 미디어 인덱스, 제품 메타데이터를 종합하여 계층적 요약 JSON을 생성한다.
- **핵심 역할**: LLM을 사용하여 수많은 인용구 중 **테마당 2-5개를 Sequential Greedy 방식으로 선정**하고, 테마별 `root_cause`, `purchase_guidance` 등의 필드를 생성한다.
  - **Sequential Greedy 선택법**: ① anchor (helpful 최고) → ② contrast (반대 sentiment + vivid) → ③ hook (유머, optional) → ④-⑤ supplementary (추가 맥락, optional). 각 quote에 `selection_reason` 태그가 부여되어 Writer 에이전트가 용도별 배치에 활용한다.
- **참고**: LLM 지시서(Prompt)는 스크립트 내부에 직접 임베딩되어 관리된다.
- 출력: `datas/mapped_data.json`, `datas/summary.json`, `datas/theme_analysis.json`

#### Showrunner 실행 규칙

- `datas/mapped_data.json`과 `datas/theme_analysis.json`을 직접 읽고 핵심 통계(별점 변화 %, 가장 충격적인 인용구, 테마별 긍부정 비율)를 내재화한다.
- 특정 테마에 대해 더 깊은 리뷰가 필요하면 `filter_data.py`를 추가 실행한다.

```bash
python tools/filter_data.py --input datas/buying_guide_extracted.csv \
    --theme "Battery Life" --top_n 15 --output ./tmp/theme_context.csv
```

---

### Phase 1 — 대본 작성 & 릴레이 검수 (Multi-Agent Pipeline)

| 항목 | 내용 |
|------|------|
| **슬래시 커맨드** | `/phase1_write` → `/phase1_review` |
| **입력 조건** | `datas/summary.json` |
| **완료 마커** | `datas/script_output.json` |

#### Phase 1-A: Architect & Writer 초안 생성 (`/phase1_write`)

**Step 0 — 필터링된 데이터 준비**

토큰 비용 최적화를 위해 `summary.json`을 각 Agent가 실제 필요한 필드만 포함하도록 필터링한다.

```bash
python tools/filter_summary.py --profile architect
python tools/filter_summary.py --profile writer
```

- **architect**: 구조 결정 필드만 (3.2K, 93% 절감)
- **writer**: 나레이션 필드만, 미디어 필드 제거 (28K, 36% 절감)

**Step 1 — Architect Agent** → `datas/scene_outline.json`

`summary_architect.json` (필터링된 데이터)에서 구조 결정에 필요한 필드를 읽는다. 콘텐츠 필드(`evidence_quotes`, `root_cause` 등)는 포함되지 않는다.

의사결정 흐름:

1. **테마 선별**
   - `mention_count >= 30` → 반드시 포함
   - `is_trending: true` → mention_count 무관 강제 포함
   - 나머지 → `excluded_themes[]`에 사유와 함께 제외

2. **테마 병합**
   - mention_count 2배 이내 + 관련 주제 → 단일 씬으로 병합
   - 같은 물리적 하위시스템 → mention_count 차이 무관 병합 (3-way 허용)
   - `merge_reason`에 병합 사유 + 블록 배분 근거 필수 기록
   - 블록 수는 Architect 재량 (contested 서브테마 최소 2블록, 총 24블록 상한 준수)

3. **씬 순서 결정 (Narrative Arc)**
   - Contested 테마 (긍정 비율 ≥ 30%) → 앞쪽 배치 (긍정 블록으로 시작)
   - 순수 부정 테마 → 심각도 오름차순 (2-tier: 부정 비율 1차, mention_count 2차)
   - 가장 심각한 부정 패턴 → 마지막 (Verdict 직전 클라이맥스)
   - Trending 테마 → 자기 감성 tier 내에서 앞으로 당김 (클라이맥스 슬롯 불가침)

4. **런타임 가드** — 총 블록 16~18 목표 (22 hard limit), 테마 씬 4~6 목표 (7 max)

5. **Teaser → Payoff** — Hook에서 던진 떡밥은 3씬 이내에 해소

**Step 2 — Writer Agent** → `datas/draft_script.json`

`summary_writer.json` (필터링된 데이터)를 사용하여 Architect의 구조를 **변경하지 않고** narration, visual_blueprint(내러티브 스케치), evidence_quotes를 채워 대본 초안을 작성한다. `bgm_mood`는 Writer가 작성하지 않으며, Phase 1-B에서 Tone Editor가 배정한다.

#### Phase 1-B: Multi-Agent Review + Head Writer Polish (`/phase1_review`)

**Step 0 — 필터링된 데이터 준비**

각 검토 에이전트가 필요한 필드만 포함하는 필터링된 데이터를 생성한다.

```bash
python tools/filter_summary.py --profile data_validator
python tools/filter_summary.py --profile tone_editor
python tools/filter_summary.py --profile visual_producer
python tools/filter_summary.py --profile final_assembler
```

- **data_validator**: 수치 검증 필드만 (18K, 59% 절감)
- **tone_editor**: 톤/유머 필드만 (9.4K, 79% 절감)
- **visual_producer**: has_media 플래그만 (4.4K, 90% 절감)
- **final_assembler**: 교차 검증 필드만 (10.6K, 76% 절감)

> **반드시 `/phase1_write`와 다른 새 세션에서 실행한다.** 초안을 쓴 컨텍스트 없이 검증해야 확증 편향이 차단된다.

#### 5개 에이전트의 순차 릴레이

5명의 특수 목적 에이전트가 릴레이로 초안을 점검하고 마지막에 창작 퇴고를 수행한다. 각 에이전트는 자기 소유 필드만 수정한다:

| 순서 | 에이전트 | 소유 필드 | 수정 불가 필드 |
|------|---------|----------|-------------|
| 1 | **Data Validator** | narration 내 수치, evidence_quotes 메타 | 톤, visual, bgm, 씬 순서 |
| 2 | **Tone Editor** | narration 톤/문구, is_humorous, bgm_mood | visual, evidence_quotes, 수치 |
| 3 | **Visual Producer** | visual_blueprint, visual_complexity | narration, evidence, bgm |
| 4 | **Final Assembler** | 교차 정합성 확인 후 전체 병합 | — |
| 5 | **Head Writer** | narration 창작 퇴고 (음성 일관성, 킬러 라인, 에코) | 숫자, evidence_quotes, visual, bgm, 씬 순서 |

#### Head Writer 호리스틱 폴리시 (최종 창작 단계)

`.agent/skills/reviewlens_head_writer/SKILL.md` 참조. 전체 스크립트를 연속 12분 영상으로 읽고:

1. **Voice Consistency Scan**: 페르소나("The Warm Skeptic") 일관성, 캐치프레이즈 중복 검사
2. **Dead Weight Elimination**: 불필요한 문장 삭제, 페이싱 프로필 내 유지
3. **Killer Line Audit**: 기억할 명대사 3-4개 보증, 분산 배치
4. **Cross-Script Echo Engineering**: Hook ↔ Verdict 에코, 테마 메타포 재등장
5. **Cognitive Journey Validation**: Forward reference, "So what?" 검사
6. **Word Count Re-Verification**: 모든 수정 후 pacing_profile 재확인

- **출력**: `datas/script_output.json` (최종 확정본)

---

### Phase 2 — 나레이션 & 타임스탬프 동기화

| 항목 | 내용 |
|------|------|
| **슬래시 커맨드** | `/phase2_narration` |
| **입력 조건** | `datas/script_output.json` |
| **완료 마커** | `datas/narration_audio/manifest.json`, `datas/word_timestamps.json` |

#### Step 1: TTS 프롬프트 작성 후 합성

1. `.agent/skills/reviewlens_narration_agent/SKILL.md`를 읽는다.
2. 각 블록별로 5요소 프레임워크(Audio Profile / Scene / Director's Notes / Sample Context / Transcript)로 프롬프트를 작성하여 `./tmp/tts_prompt_block_XX.txt`에 저장한다.
3. 아래 명령으로 블록별 WAV 파일을 생성한다.

```bash
python tools/tts_synthesize.py \
    --prompt-file  ./tmp/tts_prompt_block_XX.txt \
    --system-file  ./tmp/tts_system.txt \
    --output       datas/narration_audio/BLOCK_ID.wav \
    --voice        Kore \
    --model        gemini-2.5-pro-preview-tts
```

stdout 출력 (블록별 manifest 빌드에 사용):

```json
{"audio_path": "datas/narration_audio/BLOCK_ID.wav", "actual_duration_sec": 4.235}
```

1. 모든 블록 합성 후 manifest를 `datas/narration_audio/manifest.json`에 저장한다.

#### Step 2: 타임스탬프 정렬

```bash
python tools/word_align.py \
    --audio-dir    datas/narration_audio/ \
    --manifest     datas/narration_audio/manifest.json \
    --script       datas/script_output.json \
    --output       datas/word_timestamps.json \
    --updated-script datas/final_script_with_narration.json
```

- 출력: `datas/word_timestamps.json` (각 단어의 `start`, `end` 시간 초 단위)
- 출력: `datas/final_script_with_narration.json` (타임스탬프 + 절대 타임라인 병합 대본)

#### Manifest 표준 스키마

모든 manifest 생산/소비 도구(`tts_synthesize.py`, `runner_phase2_tts.py`, `run_full_pipeline.py`, `word_align.py`)가 공유하는 표준 구조:

```jsonc
{
  "<block_id>": {
    "audio_path": "datas/narration_audio/<block_id>.wav",
    "actual_duration_sec": 4.235,       // 반드시 이 키 이름 사용
    "word_timestamps": [...]            // word_align이 병합 (선택적)
  }
}
```

#### 자동화 러너 (수동 TTS 대신 사용)

| 러너 | 방식 | 범위 |
|------|------|------|
| `run_full_pipeline.py` | subprocess + stdout 캡처로 manifest 빌드 | Phase 2 전체 + Phase 3-1 |
| `runner_phase2_tts.py` | `tts_synthesize` 직접 import | Phase 2 전체 |

---

### Phase 3 — B-roll 매핑 & AI 미디어 생성 *(최종 단계)*

| 항목 | 내용 |
|------|------|
| **슬래시 커맨드** | `/phase3_broll` |
| **입력 조건** | `datas/script_output.json`, `datas/narration_audio/manifest.json`, `datas/word_timestamps.json` |
| **완료 마커** | `datas/script_with_media.json` (모든 블록에 `broll_asset` 경로가 채워진 상태) |

#### 실행 규칙

> **핵심 원칙**: 모든 블록은 반드시 B-roll 에셋을 가져야 한다. 빈 슬롯은 허용되지 않는다.

**Phase 3-1: B-roll 자동 매핑**

```bash
python tools/broll_mapper.py \
    --script       datas/script_output.json \
    --media-dir    datas/ \
    --theme-analysis datas/theme_analysis.json \
    --output       datas/script_with_media.json
```

- `media_index.json`의 키워드/LLM 분석을 활용해 스크립트 블록에 맞는 기존 영상/사진을 자동 매핑한다.
- 기존 영상이 없으면 사진 몽타주(3~8장)로 폴백한다.

**B-roll 우선순위 (엄수)**

| 우선순위 | 소스 | 조건 |
|---------|------|------|
| 1순위 | 기존 영상 (`one_product/movies/`) | 키워드/LLM 매치 성공 |
| 2순위 | 사진 몽타주 (`one_product/photos/`) | 영상 매치 실패 시 |
| 3순위 | AI 생성 영상/이미지 | 기존 에셋 없을 때만 |

**Phase 3-2: AI 미디어 생성 (빈 슬롯 보충)**

- `script_with_media.json`에서 `broll_asset`이 비어있는 블록을 식별한다.
- 블록의 나레이션 맥락, 감정 톤, 제품 정보를 반영한 프롬프트를 작성하여 `./tmp/gen_prompt_block_XX.txt`에 저장한다.

```bash
# 이미지 생성 — Imagen 방식 (정적 보조 블록용)
python tools/gen_media.py \
    --type         image \
    --prompt-file  ./tmp/gen_prompt_block_XX.txt \
    --output       datas/generated_media/images/block_XX.png \
    --aspect-ratio 16:9 \
    --model        imagen-4.0-fast-generate-001

# 이미지 생성 — Gemini 방식 (대안)
python tools/gen_media.py \
    --type         image \
    --prompt-file  ./tmp/gen_prompt_block_XX.txt \
    --output       datas/generated_media/images/block_XX.png \
    --aspect-ratio 16:9 \
    --model        gemini-3.1-flash-image-preview

# 영상 생성 (동적 블록용: 스크롤 몽타주, 타임라인 등)
python tools/gen_media.py \
    --type         video \
    --prompt-file  ./tmp/gen_prompt_block_XX.txt \
    --output       datas/generated_media/videos/block_XX.mp4 \
    --aspect-ratio 16:9 \
    --model        veo-3 \
    --timeout      300
```

> **주의**: Veo 영상 생성은 현재 SDK 제한으로 더미 파일이 생성될 수 있다. 결과 파일의 유효성을 반드시 확인한다.

#### 완료 기준 및 핸드오프

- `datas/script_with_media.json` 저장 완료
- **모든 블록의 `broll_asset` 경로가 채워진 상태** 확인
- `datas/` 디렉토리 전체를 외부 Remotion 렌더링 프로젝트에 전달

---

## tools/ 스크립트 역할 전체 요약

| 파일 | Phase | 역할 |
|------|-------|------|
| `absa.py` | 0 | 리뷰 Aspect-Based Sentiment Analysis. 테마별 긍/부정 비율 집계 |
| `media_indexer.py` | 0 | 영상/사진 파일을 Gemini Vision으로 분석, B-roll 매핑용 인덱스 생성 |
| `data_bridge.py` | 0 | 여러 분석 결과를 단일 구조화 JSON으로 통합 |
| `filter_summary.py` | 1~3 (필터링) | summary.json을 Agent별로 필터링 (36~93% 토큰 절감) |
| `filter_data.py` | 0 (보조) | 특정 테마의 리뷰만 필터링하여 CSV로 출력 |
| `check_quotes.py` | 0 (보조) | summary.json 인용구 품질 진단 리포트 |
| `config.py` | — | 공유 설정: 모델 ID, 경로 상수, TTS/동시성 파라미터 |
| `tts_synthesize.py` | 2 | Gemini TTS API 호출, 블록별 WAV 나레이션 파일 생성 |
| `word_align.py` | 2 | 오디오 파일과 대본 텍스트의 단어 수준 타임스탬프 정렬 |
| `broll_mapper.py` | 3 | 스크립트 블록에 기존 미디어 에셋 자동 매핑 |
| `gen_media.py` | 3 | Imagen/Gemini/Veo AI 모델로 이미지, 영상 생성 |
| `run_full_pipeline.py` | 2~3 | Phase 2(TTS + manifest 빌드 + 정렬) → Phase 3-1(B-roll 매핑) 자동화 |
| `runner_phase2_tts.py` | 2 | Phase 2 자동 실행 (tts_synthesize 직접 import + word_align subprocess) |

---

## Gemini API 모델 참조

| 용도 | 모델 ID |
|------|---------|
| 리뷰 분석 / 데이터 처리 | `gemini-3.1-flash-lite-preview` |
| TTS 나레이션 합성 | `gemini-2.5-pro-preview-tts` (Voice: Kore) |
| STT 단어 정렬 | `gemini-3.1-flash-lite-preview` |
| 이미지 생성 (Imagen) | `imagen-4.0-fast-generate-001` |
| 이미지 생성 (Gemini) | `gemini-3.1-flash-image-preview` |
| 영상 생성 | `veo-3` |

---

## 재개 가이드

작업 중단 시, 아래 파일의 존재 여부로 재개 지점을 확인한다.

| 체크 파일 | 의미 | 다음 실행 |
|----------|------|----------|
| `datas/mapped_data.json` 없음 | Phase 0 미완료 | `/phase0_data` |
| `datas/scene_outline.json` 없음 | Phase 1-A 미완료 | `/phase1_write` |
| `datas/draft_script.json` 없음 | Phase 1-A 미완료 | `/phase1_write` |
| `datas/script_output.json` 없음 | Phase 1-B 미완료 | `/phase1_review` (새 세션) |
| `datas/narration_audio/manifest.json` 없음 | Phase 2 미완료 | `/phase2_narration` |
| `datas/script_with_media.json` 없음 | Phase 3 미완료 | `/phase3_broll` |
| 위 모두 존재 + 모든 `broll_asset` 채워짐 | **파이프라인 완료** | Remotion 렌더 프로젝트로 핸드오프 |

### 롤백 절차

| Phase | 삭제 대상 | 재실행 |
|-------|----------|--------|
| 0 | `datas/theme_analysis.json`, `datas/mapped_data.json`, `datas/summary.json` | `/phase0_data` |
| 1 | `datas/scene_outline.json`, `datas/draft_script.json`, `datas/script_output.json` | `/phase1_write` → `/phase1_review` |
| 2 | `datas/narration_audio/` 디렉토리 전체 | `/phase2_narration` |
| 3 | `datas/script_with_media.json`, `datas/generated_media/` | `/phase3_broll` |

---

## 핵심 데이터 규칙

대본 작성 및 검수 시 반드시 준수해야 하는 규칙 요약. 상세 내용은 각 에이전트 SKILL 문서 참조.

### 데이터 무결성

| # | 규칙 | 예시 |
|---|------|------|
| 1 | `sentiment_distribution.negative` ≠ 특정 이벤트 발생 횟수 | "39 buyers flagged audio issues" (O) / "39 speakers failed" (X) |
| 2 | 동일 데이터 포인트는 스크립트 전체에서 동일 수치 | Hook의 "$280" ↔ Verdict의 "$280" |
| 3 | evidence_quotes는 해당 블록 narration의 구체적 주장을 직접 뒷받침 | 스피커 고장 얘기에 바람 소음 인용 (X) |
| 4 | `highlight_phrase`는 원본 텍스트의 case-insensitive substring | |
| 5 | `root_cause`는 LLM 추론 — 사실이 아닌 추정으로 표현 (hedging) | "Reviews point to X as a likely factor" |
| 6 | `mention_count < 15`: 절대 수치 먼저 / `< 10`: 퍼센트 사용 금지 | "Of the 9 reports, 6 appeared recently" |
| 7 | Anti-Repetition: 동일 서술 진입 패턴 반복 금지 | 매 테마를 "X reviewers discussed Y"로 시작 (X) |

### 금지어 카테고리 (Tone Editor 관할)

| 카테고리 | 금지어 예시 |
|---------|-----------|
| Lazy Transitions | "Moving on to", "Next", "Furthermore", "In conclusion" |
| AI Hype | "Game-changer", "Revolutionary", "Delve", "Unveil" |
| Vague Quantifiers | "Many users", "Some buyers" → 반드시 구체적 숫자 |
| Emotional Filler | "It's important to note", "Picture this", "Imagine" |
| Courtroom Drama | "Crime scene", "Damning evidence", "Prosecution" |

---

## 브랜드 원칙 (Showrunner 필독)

| 항목 | 규칙 |
|------|------|
| **타겟** | 글로벌 영어권 유튜브 시청자 (US, UK, CA, AU) |
| **언어** | 나레이션, 자막, UI 텍스트 전부 영어 |
| **톤** | "Cold Data, Warm Editing" — "Sharing a Discovery" 어조의 분석적이지만 따뜻한 친구 |
| **절대 금지** | 브랜드 공격, 감정 과장, 유튜브 밈/슬랭, Amazon 로고, Ember폰트, 오렌지색(#FF9900) |
| **팔레트** | Green(긍정) / Red(부정) / Blue(정보) / Gray(중립) |
| **증거 시스템** | Data(40%) + 텍스트 인용(30%) + 사진 증거(25%) + 브리지(5%) |
| **레퍼런스 DNA** | Vox (나레이션-비주얼 싱크) / Wendover (데이터 라벨링) / Kurzgesagt (점진적 빌드업) |
| **씬 예산** | 총 블록 16-18 (max 22), 테마 씬 4-6 (max 7), ~35초/블록 기준 9-11분 |

---

## .agent/skills/ 에이전트 스킬 요약

### 입력 데이터 필터링 (Token 최적화)

각 에이전트는 필터링된 `summary.json` 버전을 입력받아 필요한 필드만 context에 포함된다:

| Agent | 입력 파일 | 기본 크기 | 필터링 후 | 절감 |
|-------|----------|---------|---------|------|
| Architect | `summary_architect.json` | 43.8K | 3.2K | 93% |
| Writer | `summary_writer.json` | 43.8K | 28K | 36% |
| Data Validator | `summary_data_validator.json` | 43.8K | 18K | 59% |
| Tone Editor | `summary_tone_editor.json` | 43.8K | 9.4K | 79% |
| Visual Producer | `summary_visual_producer.json` | 43.8K | 4.4K | 90% |
| B-roll Agent | `summary_broll.json` | 43.8K | 15.6K | 64% |
| Final Assembler | `summary_final_assembler.json` | 43.8K | 10.6K | 76% |

필터링은 각 Phase 커맨드의 Step 0에서 자동 수행된다. 원본 `summary.json`은 유지되며, 필터링된 파일은 `datas/summary_{profile}.json` 패턴으로 생성된다.

### 에이전트별 역할

| 스킬 폴더 | 역할 | 소유 필드 |
|----------|------|----------|
| `reviewlens_global/` | 전체 프로젝트 목적, 브랜드 원칙, 절대 규칙 (모든 에이전트 필독) | — |
| `reviewlens_architect_agent/` | 씬 구조 설계, 테마 선택/병합/제외, 길이 제한 | 씬 구조, 블록 수, 테마 할당 |
| `reviewlens_writer_agent/` | 대본 JSON 작성, Anti-repetition, 소수 데이터 방어 | narration, visual_blueprint, evidence_quotes |
| `reviewlens_data_validator/` | 숫자 무결성, 증거 인용구 확인, 스몰 샘플 왜곡 방지 | narration 내 수치, evidence_quotes 메타 |
| `reviewlens_tone_editor/` | 영상 페이스, BGM 톤 대비, 금지어 배제, 유머 쿼터제 | narration 톤/문구, is_humorous, bgm_mood |
| `reviewlens_visual_producer/` | visual_blueprint 톤 제어, Remotion 호환성 태깅 | visual_blueprint, visual_complexity |
| `reviewlens_head_writer/` | **[NEW]** 홀리스틱 창작 퇴고, 음성 일관성, 킬러 라인, 크로스 스크립트 에코 | narration (창작 퇴고만) |
| `reviewlens_narration_agent/` | 5요소 TTS 프롬프트, 감정 튜닝, Director's Notes 작성, 평면 텍스트 플래깅 | TTS 프롬프트 |
| `reviewlens_broll_agent/` | B-roll 우선순위 매핑, AI 생성 모델 정책, 사진 몽타주 규칙 | broll_asset |

---

---

## Script Quality Elevation (2026-03-29 업데이트)

Phase 1 파이프라인이 **음성 품질 최적화 + 의도적 리듬 변주 + 창작 퇴고** 기능을 추가했습니다.

### 주요 개선 사항

#### 1. Head Writer 홀리스틱 패스 (새 에이전트)
- Final Assembler 이후 전체 스크립트를 연속 12분 영상으로 읽음
- Voice consistency, dead weight elimination, killer lines, cross-script echoes 확인
- 전문 방송 수준의 창작 품질 보증

#### 2. Pacing Profile 시스템 (CLAUDE.md §7)

```text
breathe:   40-55 words (20-25초)  — Hook Cold Open, 감정 홀드 순간
standard:  65-80 words (30초)     — 대부분 테마 블록, 제품 소개
dense:     75-85 words (35초)     — 데이터 고밀도 순간, 다중 통계
```
- Architect가 각 블록에 `pacing_profile` 지정
- Writer/Tone Editor/Data Validator가 프로필별 word count 가드 준수
- 의도적 리듬 변주로 시청자 참여도 증진

#### 3. Speech-Delivery Optimization (Writer SKILL 추가)

Writer 단계부터 TTS 음성 친화성 확보:
- 숫자 발음 선택 (scientific notation 금지)
- 자음 클러스터 회피 (s/sh/ch 연쇄 방지)
- Breath-point 아키텍처 (25단어 이상 쉼표 없음 금지)
- Evocative vs neutral (방향만으로 살릴 수 없는 평면 텍스트 배제)

#### 4. Narration Agent 피드백 경로 (Phase 2 연계)

- Phase 2에서 발견된 "평면 텍스트" 블록을 `tmp/flat_text_flags.json`으로 기록
- `major` 플래그: 나레이션 수동 재작성 + 재합성 루프
- `minor` 플래그: TTS 방향으로 보상 가능

#### 5. Final Assembler Distance Re-verification (CHECK 5 확장)

- Tone Editor의 씬 순서 재배치가 teaser→payoff 거리(3씬 한계)를 초과하지 않는지 재검증
- 구조적 긴장 유지 보증

#### 6. Narration Agent 대명사 수정

- CLAUDE.md §2 "Corporate/Team Pronouns" 규칙 준수
- "We analyzed" → "I analyzed", "our dataset" → "the dataset"
- 페르소나("The Warm Skeptic") 1인칭 일관성

### 에이전트 아키텍처 (업데이트된 릴레이)

```text
Phase 1-A                      Phase 1-B (5개 에이전트 순차)                Phase 2
┌─────────────────────────┐    ┌──────────────────────────────────────┐    ┌────────────────┐
│ Architect + Writer       │───→│ 1. Data Validator                    │───→│ Narration Agt. │
│ (구조 + 초안)           │    │ 2. Tone Editor                       │    │ (TTS 프롬프트) │
│                         │    │ 3. Visual Producer                   │    │ + 음성 검증    │
└─────────────────────────┘    │ 4. Final Assembler                   │    └────────────────┘
                               │ 5. Head Writer (NEW)                 │
                               └──────────────────────────────────────┘
```

### 핵심 파일 변경

| 파일 | 변경 사항 |
|------|---------|
| `CLAUDE.md` | §7 Pacing Profiles 추가, Agent Architecture 테이블에 Head Writer 행 |
| `.agent/skills/reviewlens_head_writer/` | **새 SKILL.md** (6개 CHECK) |
| `.agent/skills/reviewlens_writer_agent/` | Speech-Delivery Optimization 섹션 + pacing_profile 필드 |
| `.agent/skills/reviewlens_architect_agent/` | block_pacing 필드 + JSON 예시 업데이트 |
| `.agent/skills/reviewlens_narration_agent/` | Flat Text Flagging 섹션, We/Our→I 수정 |
| `.agent/skills/reviewlens_final_assembler/` | CHECK 5 distance re-verification 추가 |
| `.agent/commands/phase1_review.md` | Step 5 (Head Writer) 추가, 완료 기준 업데이트 |
| `.agent/commands/phase2_narration.md` | Step 3.7 flat_text_flags 검사 추가 |

---

## TODO

> 파이프라인 완료 후 처리할 작업 목록.

- [ ] **타이틀/썸네일 전략 설계** — `/phase3_broll` 완료 후 진행. 스크립트 안의 손해 트리거(928 helpful votes, 100% 불량률, 배터리 10% 드레인 등)를 썸네일과 타이틀 전면에 꺼내는 클릭 유도 구조 설계. "좋은 분석 콘텐츠"에서 "안 보면 손해인 콘텐츠"로 전환하는 외부 패키징 작업.
