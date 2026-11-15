# 다음 세션 이어가기 가이드

**작성일**: 2026-11-15
**용도**: Claude Code 세션 종료 후 새 세션에서 작업 재개 시 로드할 요약·안내

---

## 🔄 새 세션 시작 시 할 일 (순서대로)

### 1. 첫 메시지 템플릿
```
안녕. 한강 채식주의자 중문 번역본 독자수용 연구 박사학위논문 작업 중.
이전 세션에서 지금까지의 진행을 저장소에 기록해두었어.

다음 파일들을 읽고 상황 파악해줘:
- docs/08_direction_and_roadmap.md (결정 로그 D1~D19)
- docs/20_thesis_toc_virtual.md (최종 목차 v2.0, 5장 300쪽)
- docs/25_boundary_analysis_findings.md (1차 분석 결과)
- docs/26_methodology_pivot_decisions.md (최근 결정 D17~D19)
- docs/27_resume_guide_next_session.md (본 파일)

읽고 다음 작업으로 바로 넘어가자: [여기에 다음 작업 적기]
```

### 2. 데이터 재업로드 안내
세션이 종료되면 **엑셀 원본 6개는 다시 업로드** 필요:
- douban_comment_2013.xlsx (단평 451건)
- douban_comment_2016.xlsx (단평 537건)
- douban_comment_2021.xlsx (단평 1,363건)
- douban_review_2013.xlsx (장평 pool, 2,295건)
- douban_review_2016.xlsx (장평 pool, 2,295건)
- douban_review_2021.xlsx (장평 pool, 2,295건)

**위치**: Google Drive 또는 노트북 로컬 보관

---

## 📂 저장소 파일 지도 (2026-11-15 기준)

### 🎯 최우선 참조 파일
```
docs/08_direction_and_roadmap.md   ← 19개 방향성 결정 로그
docs/20_thesis_toc_virtual.md      ← 최종 목차 v2.0 (5장, 300쪽)
docs/25_boundary_analysis_findings.md ← 1차 분석 결과
docs/26_methodology_pivot_decisions.md ← D17-D19 최근 결정
docs/27_resume_guide_next_session.md   ← 본 파일
```

### 📚 전체 설계 문서 (docs/)
```
01_research_design.md         3쌍 번역본 비교 설계
02_thesis_outline.md          논문 구조 (초기 버전)
03_methodology_notes.md       방법론 노트 D1·D2·D3
04_ai_disclosure.md           AI 활용 공시
05_sentiment_methodology.md   감성 분석 (현재 보류)
06_prd_douban_crawler.md      더우반 크롤러 PRD
07_prd_yes24_crawler.md       Yes24 크롤러 PRD
08_direction_and_roadmap.md   ⭐ 19개 결정 로그
09_research_questions.md      MRQ + 4 SRQ
10_philosophical_chapter.md   Ch 7 철학 종합 (통합 전 버전)
11_title_case_showcase.md     제목 번역 케이스
12_reception_vs_response.md   D6 Iser 채택
13_multidisciplinary_framework.md  4학제 프레임
14_thesis_title_and_mrq.md    논문 제목 확정
15_censorship_norms_reframe.md Toury 규범 재정의
16_philosophical_lineages.md  두 철학 계보
17_final_skeleton.md          논문 뼈대
18_artistic_translation_placement.md  예술적 번역 배치
19_final_thesis_proposal_for_advisor.md  지도교수용 제안서
20_thesis_toc_virtual.md      ⭐ 최종 목차 v2.0
21_three_tier_triangulation.md  3층 삼각 (D12, 현재 질적 중심으로 전환)
22_dialectical_diagrams.md    변증법 회로 도표
22_visualization.html         HTML 시각화
23_nonhuman_turn_response.md  비인간적 전환
24_trff_framework.md          TRFF 프레임
25_boundary_analysis_findings.md  ⭐ 1차 분석 결과
26_methodology_pivot_decisions.md ⭐ D17-D19 전환 결정
27_resume_guide_next_session.md   ⭐ 본 파일
```

### 💻 코드 (code/)
```
00_setup.py, 01_preprocessing.py, 02_tfidf.py, 03_lda.py
04_sentiment.py, 04b_sentiment_validation.py, 04c_sentiment_stats.py
05_network.py, 06_statistics.py, requirements.txt
```

### 🕷 크롤러 (crawler_douban/, crawler_yes24/)
```
crawl.py (CLI 단일 파일)
config.yaml
README.md
__init__.py
```

### 🌐 GUI 앱
```
app.py (Streamlit)
```

### 📚 참고 자료 (references/)
```
web_scraping_tutorial_summary.md
semiotics/
  README.md
  professor_intro_draft.md
  chesterman_2005_approaches.md
  lotman_cultural_interaction.md
  discussion_board_drafts.md
```

---

## 🎯 다음 세션 우선 작업 (후보)

### A. 질적 코딩 시연 (권장)
**목표**: 경계 수사 포함 리뷰 10~20편 추출 후 실제 코딩 시연
```
준비물: 엑셀 6개 재업로드
작업 흐름:
  1. 경계 수사 포함 리뷰 자동 추출
  2. 각 리뷰에 개방 코드 할당 (수동 시연)
  3. 축 코딩으로 범주 통합
  4. 선택 코딩으로 핵심 담론 도출
```

### B. 코딩북 설계
**목표**: 체계적 코딩 범주 사전 구축
```
작업 흐름:
  1. 연역적 코딩 범주 (이론 기반):
     - 영혜 수용 프레임: 피해자/저항자/이상자/예술가
     - 주제 프레임: 페미니즘/가족폭력/생태/실존
     - 월경/내재 범주
  2. 귀납적 코딩 범주 (데이터 기반):
     - 콘코던스 샘플에서 발견된 범주들
  3. 코더간 신뢰도 검증 설계
```

### C. 선별 표본 추출
**목표**: 질적 코딩 대상 60~90편 선정
```
전략:
  - 각 판본 단평에서 경계 수사 포함 리뷰 20~30편
  - 장평 pool에서 publisher 필터링으로 20편 추가
  - 다양성 확보 (Pre/Post Nobel, 긍정/부정, 길이 등)
```

### D. 이론 챕터 집필 착수
**목표**: Ch 2 초안 작성
```
우선순위:
  - 2.6 Bakhtin·Lotman 절 (Ch 4.4 직접 지지)
  - 2.3 번역규범 (Ch 4.1 지지)
  - 2.4 독자수용·독자반응 (전체 지지)
```

### E. 다른 실증 분석
```
- 4.1 검열·삭제 (성적 장면) 분석
- 4.2 파라텍스트 분석
- 4.3 네 인물 분석
```

---

## ⚠️ 주의사항

### 1. 엑셀 데이터 특성 (잊지 말 것)
- **단평은 판본별 완전 분리** (comment_id 중복 0건)
- **장평은 pool 데이터** (세 파일 같음, publisher로만 구분)
- publisher 분포:
  - 2013중경: 0건 (분석 불가)
  - 2016漫遊: 88-100건
  - 2021四川: 2,137건 (압도적)
- → **장평 판본별 비교는 매우 제한적**

### 2. Nobel 효과 통제
- 2024-10-10 이후 리뷰는 별도 (D3)
- 특히 2016본 단평 86.6%가 Post-Nobel (타이완본 재주목)

### 3. 양적 분석의 한계 (D19)
- N 부족으로 χ² 유의성 확보 어려움
- MNI 지수는 **즉석 명명이었음** → "상대 비율"로 서술

### 4. 질적 코딩 중심 (D18)
- 양적은 **스크리닝 도구**로 축소
- 핵심 분석은 **주제 분석(Braun & Clarke)**

---

## 📊 19개 방향성 결정 요약 (D1~D19)

| # | 결정 | 상태 |
|---|------|------|
| D1 | 한국 baseline = 해석적 참조 | ✅ 확정 |
| D2 | 텍스톰 = 검증 도구 | ✅ 확정 |
| D3 | Nobel 전후 = 분리 분석 | ✅ 확정 |
| D4 | Ch 7 철학적 종합 신설 | ⚠️ D17로 흡수 (4.4로 통합) |
| D5 | 제목 번역 케이스 = 관통 실 | ✅ 확정 |
| D6 | 독자수용(Iser) 채택 | ✅ 확정 |
| D7 | 4학제 × 4 SRQ 매핑 | ✅ 확정 |
| D8 | 논문 제목 확정 | ✅ 확정 |
| D9 | 하이재킹 → 번역규범(검열) | ✅ 확정 |
| D10 | 두 철학적 계보 | ✅ 확정 |
| D11 | 예술적 번역 배치 (4.4) | ✅ 확정 |
| D12 | 3층 삼각 분석법 | ⚠️ 질적 중심으로 수정 (D18) |
| D13 | 비인간적 전환 응답 | ✅ 확정 |
| D14 | TRFF 프레임 신설 | ✅ 확정 |
| D15 | Lotman 5단계 모델 | ✅ 확정 |
| D16 | Chesterman 4접근법 | ✅ 확정 |
| **D17** | **논문 구조 5장 통합** | ✅ 확정 |
| **D18** | **양→질 중심 전환** | ✅ 확정 |
| **D19** | **MNI → 상대 비율 서술** | ✅ 확정 |

---

## 🚀 다음 세션 첫 실행 체크리스트

- [ ] 저장소 최신 pull
- [ ] 엑셀 6개 재업로드
- [ ] 이 문서(docs/27) 및 docs/08·20·25·26 읽기
- [ ] 다음 작업 선택 (A~E 중)
- [ ] 작업 시작 전 "지금까지 상황 요약해줘" 요청

---

## 변경 이력
- v1.0 (2026-11-15): 최초 작성. 새 세션 이어가기용.
