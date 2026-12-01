# 제목 번역 분석 코드 (§4.2.2용)

**작성일**: 2026-12-01
**목적**: 사용자 원 문서(파라텍스트로서의 제목 번역) §5.1~§5.4 데이터 분석
**결과 기록**: `/home/user/-/docs/29_title_analysis_results.md`
**1페이지 요약**: `/home/user/-/docs/30_overnight_summary_1pager.md`

## 스크립트 목록

| 순서 | 파일 | 역할 | 사용자 문서 매핑 |
|------|------|------|-----------------|
| 0 | `00_load_data.py` | 데이터 로드, 장평 자기 판본 분리, Nobel 전후 플래그 | §4.4 |
| 1 | `01_title_mentions.py` | 지표 ①②: 제목 언급 + 미적 거리 | §4.3 ①②, §5.1·§5.2 |
| 2 | `02_vocabulary.py` | 지표 ③: 이념 vs 몸·존재 어휘 분포 (LogOdds) | §4.3 ③, §5.3 |
| 3 | `03_narrative_proxy.py` | 지표 ④: 내러티브 유형 양적 proxy | §4.3 ④, §5.4 |
| 4 | `04_kwic.py` | KWIC 콘코던스 (주요 어휘 ±25자 맥락) | §4.3 보조 |

## 실행 순서

```bash
cd /home/user/-/code/title_analysis
python3 00_load_data.py       # corpus.pkl 생성
python3 01_title_mentions.py  # 지표 ①②
python3 02_vocabulary.py      # 지표 ③
python3 03_narrative_proxy.py # 지표 ④
python3 04_kwic.py            # KWIC
```

## 재현성

- Python 3.11
- 의존성: pandas, openpyxl, jieba3, scipy, numpy
- 설치: `pip install pandas openpyxl jieba3 scipy numpy --break-system-packages`
- 랜덤 시드 없음 (현재 분석은 결정론적 집계·검정)

## 데이터 구조 (중요 발견)

이전 가정 "장평 pool은 세 파일 같음"은 **잘못되었음**. 각 장평 파일은 자기 판본 중심 수집이고, publisher 필드가 비어있거나 자기 판본 표시인 리뷰가 "자기 판본 리뷰".

```python
# 각 파일에서 자기 판본 추출 규칙
OWN_RULES = {
    '2013': ['重庆', '2013'],
    '2016': ['漫遊', '漫游', '2016'],
    '2021': ['四川', '2021'],
}
# 자기 판본: publisher 비어있음 OR 자기 규칙 매칭
# 他판본 명시된 것은 제외
```

최종 N:
- 단평: 2013(451) · 2016(537) · 2021(1,363)
- 장평: 2013(49) · 2016(113) · 2021(2,156)

## 수량 불균형 대응

1. 상대 비율(%) + 정규화(per 1000 chars)
2. Log-Odds Ratio (Monroe et al. 2008, 평활 상수 0.5)
3. χ² 독립성 검정 (유의성 참고용)

## 다음 작업 제안

1. 결과 §6 소결 사용자 검토 후 수정
2. 질적 코딩 확대 (60~90편)로 지표 ④ 본격 코딩
3. 어휘 묶음 귀납적 확장 2차 라운드
4. 표지·추천사 분석 (§4.2.3·§4.2.4) 착수
