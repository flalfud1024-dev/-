"""
영혜 주변 공출현 분석 (Q2 직접 지표의 두 번째 변형)
"독자가 영혜를 어느 쪽 측면으로 읽었는가"
- 저항·이념 어휘 vs 몸·식물 어휘를 영혜 지칭 ±20자 창에서 집계
- 쌍 B 주 분석, 쌍 A 보조
- 번역문 기준선은 1단계에서 생략 (번역본 텍스트 세션에 없음)
"""
import pandas as pd
import numpy as np
import re
from pathlib import Path
from scipy.stats import fisher_exact, mannwhitneyu

OUT = Path("/home/user/-/data/title_analysis")
corpus = pd.read_pickle(OUT / 'corpus.pkl')
corpus['date'] = pd.to_datetime(corpus['date'], errors='coerce')

# 쌍별 기간
NOBEL_CUT = pd.Timestamp('2024-10-10')
PAIR_A_START = pd.Timestamp('2016-01-01')
PAIR_B_START = pd.Timestamp('2021-01-01')

# 제목 문자열 제거
TITLE_STRS = ['《素食主义者》','《素食者》','《素食》','"素食主义者"','"素食者"',
              "'素食主义者'","'素食者'",'素食主义者','素食者']
def strip_titles(t):
    for s in TITLE_STRS:
        t = t.replace(s, '  ')
    return t
corpus['content_s'] = corpus['content'].apply(strip_titles)

# ==== Step 1. 영혜 지칭 빈도 확인 ====
print("="*78)
print(" 영혜 지칭 어휘 빈도 확인 (리뷰 전체)")
print("="*78)
CANDIDATES = ['英惠', '英慧', '英恵', '英惠的', '女主', '主人公', '妹妹', '姐姐의妹妹']
for v in ['2013','2016','2021']:
    print(f"\n[{v}판]")
    for t in ['단평','장평']:
        sub = corpus[(corpus['version']==v) & (corpus['type']==t)]
        if len(sub)==0: continue
        print(f"  {t} (N={len(sub)}):")
        for c in CANDIDATES:
            n = sub['content_s'].str.contains(c, na=False).sum()
            if n > 0:
                print(f"    {c:10s} {n:5d}건 ({n/len(sub)*100:.1f}%)")

# 영혜 지칭 최종 (姐姐=인혜, 妹妹=영혜 관점이므로 妹妹 포함)
YEONGHYE_REFS = ['英惠', '英慧', '女主', '主人公', '妹妹']

# ==== Step 2. 어휘 묶음 정의 ====
RESIST_WORDS = ['信念', '理念', '主义', '反抗', '抵抗', '觉醒', '觉悟', '意志',
                '拒绝', '选择', '抗争', '反叛', '斗争', '意识', '思想', '态度',
                '坚持', '抗议', '挑战', '革命', '立场']

BODY_WORDS = ['纯粹', '空', '净', '禁欲', '身体', '肉身', '肉体', '植物', '树',
              '花', '阳光', '光合', '绿', '叶子', '叶', '血', '骨', '皮肤',
              '骨头', '梦', '素食', '素颜', '吃素']
# 주의: '素食'은 제목 인용과 겹침. strip_titles 후 리뷰에서 '素食主义者/素食者' 뺀 뒤 '素食'만 남은 경우가 있음
# → 리뷰에서 '素食主义' (복합어)가 남을 수 있으므로 패턴 매칭으로 신중

# ==== Step 3. 영혜 지칭 주변 ±20자 창에서 어휘 공출현 집계 ====
WINDOW = 20

def extract_contexts(text, refs, window=WINDOW):
    """영혜 지칭별 ±window자 맥락 모두 반환 (겹치는 것은 합병)"""
    spans = []
    for ref in refs:
        for m in re.finditer(re.escape(ref), text):
            s = max(0, m.start()-window)
            e = min(len(text), m.end()+window)
            spans.append((s, e))
    if not spans:
        return ''
    # 겹치는 span 합병
    spans.sort()
    merged = [spans[0]]
    for s, e in spans[1:]:
        ls, le = merged[-1]
        if s <= le:
            merged[-1] = (ls, max(le, e))
        else:
            merged.append((s, e))
    return ' '.join(text[s:e] for s, e in merged)

def count_words(context, words):
    return sum(context.count(w) for w in words)

# 공존 기간 코퍼스 준비
def prepare_pair(start):
    mask = (corpus['date'] >= start) & (corpus['date'] < NOBEL_CUT) & corpus['date'].notna()
    df = corpus[mask].copy()
    df['yh_context'] = df['content_s'].apply(lambda t: extract_contexts(t, YEONGHYE_REFS))
    df['n_resist_yh'] = df['yh_context'].apply(lambda c: count_words(c, RESIST_WORDS))
    df['n_body_yh'] = df['yh_context'].apply(lambda c: count_words(c, BODY_WORDS))
    df['has_yh_ref'] = df['yh_context'].str.len() > 0
    df['total_yh'] = df['n_resist_yh'] + df['n_body_yh']
    df['resist_ratio'] = np.where(df['total_yh']>0, df['n_resist_yh']/df['total_yh'], np.nan)
    return df

pair_A = prepare_pair(PAIR_A_START)
pair_B = prepare_pair(PAIR_B_START)

print("\n" + "="*78)
print(" 분석 결과: 영혜 주변 공출현 어휘")
print("="*78)

def analyze_pair(df, v1, v2, pair_name):
    print(f"\n### {pair_name} ({v1} vs {v2}) ===")
    for t in ['단평', '장평']:
        a = df[(df['type']==t) & (df['version']==v1)]
        b = df[(df['type']==t) & (df['version']==v2)]
        print(f"\n  [{t}]")
        print(f"    N: {v1}={len(a)}, {v2}={len(b)}")
        # 영혜 지칭 포함 리뷰
        aY = a[a['has_yh_ref']]
        bY = b[b['has_yh_ref']]
        print(f"    영혜 지칭 포함: {v1} {len(aY)}건({len(aY)/max(1,len(a))*100:.1f}%)  "
              f"{v2} {len(bY)}건({len(bY)/max(1,len(b))*100:.1f}%)")
        # 영혜 주변에 저항·몸 어휘가 하나라도 있는 리뷰
        aC = a[a['total_yh']>0]
        bC = b[b['total_yh']>0]
        print(f"    + 저항/몸 공출현: {v1} {len(aC)}건  {v2} {len(bC)}건")
        if len(aC) < 5 or len(bC) < 5:
            print(f"    ⚠️ 공출현 리뷰 N 부족, 통계 유보")
            continue
        # 어휘 총 출현
        ya_r = a['n_resist_yh'].sum()
        ya_b = a['n_body_yh'].sum()
        yb_r = b['n_resist_yh'].sum()
        yb_b = b['n_body_yh'].sum()
        print(f"    영혜 주변 총 어휘: {v1} 저항={ya_r}, 몸={ya_b}  |  {v2} 저항={yb_r}, 몸={yb_b}")
        # 저항비율 (리뷰 단위 평균)
        rr_a = aC['resist_ratio'].mean()
        rr_b = bC['resist_ratio'].mean()
        print(f"    평균 저항비율 (리뷰): {v1} {rr_a:.3f}  {v2} {rr_b:.3f}")
        # Mann-Whitney U test (리뷰 단위 저항비율 분포 비교)
        try:
            u, p = mannwhitneyu(aC['resist_ratio'].dropna(), bC['resist_ratio'].dropna(),
                                alternative='two-sided')
            print(f"    Mann-Whitney U={u:.1f}, p={p:.4f}")
        except Exception as e:
            print(f"    U-test 오류: {e}")
        # Fisher's exact: '영혜 주변에 몸 어휘가 하나라도 있는 리뷰' 비율
        aY_body = (a['n_body_yh']>0).sum()
        bY_body = (b['n_body_yh']>0).sum()
        aY_resist = (a['n_resist_yh']>0).sum()
        bY_resist = (b['n_resist_yh']>0).sum()
        for label, ya, yb in [('영혜+저항어', aY_resist, bY_resist),
                               ('영혜+몸어', aY_body, bY_body)]:
            tbl = [[ya, len(a)-ya], [yb, len(b)-yb]]
            _, p = fisher_exact(tbl)
            print(f"    {label}: {v1} {ya}/{len(a)} ({ya/max(1,len(a))*100:.1f}%)  "
                  f"{v2} {yb}/{len(b)} ({yb/max(1,len(b))*100:.1f}%)  p={p:.4f}")
        # 몸 우세 vs 저항 우세 리뷰 비율 (대안 통제)
        a_bd = ((aC['n_body_yh'] > aC['n_resist_yh']).sum(), (aC['n_resist_yh'] > aC['n_body_yh']).sum())
        b_bd = ((bC['n_body_yh'] > bC['n_resist_yh']).sum(), (bC['n_resist_yh'] > bC['n_body_yh']).sum())
        print(f"    '몸 우세 리뷰' 비율: {v1} {a_bd[0]}/{len(aC)} ({a_bd[0]/max(1,len(aC))*100:.1f}%)  "
              f"{v2} {b_bd[0]}/{len(bC)} ({b_bd[0]/max(1,len(bC))*100:.1f}%)")
        print(f"    '저항 우세 리뷰' 비율: {v1} {a_bd[1]}/{len(aC)} ({a_bd[1]/max(1,len(aC))*100:.1f}%)  "
              f"{v2} {b_bd[1]}/{len(bC)} ({b_bd[1]/max(1,len(bC))*100:.1f}%)")
        tbl = [[a_bd[0], len(aC)-a_bd[0]], [b_bd[0], len(bC)-b_bd[0]]]
        _, p_bd = fisher_exact(tbl)
        print(f"    '몸 우세' Fisher p={p_bd:.4f}")

analyze_pair(pair_A, '2013', '2016', '쌍 A (번역가 통제, 보조)')
analyze_pair(pair_B, '2013', '2021', '쌍 B (지역 통제, 주)')

# ==== Step 4. 영혜 주변 어휘 Top-N (귀납적 확장 참고) ====
print("\n" + "="*78)
print(" 영혜 주변 어휘 분포 Top-N (리뷰 전체에서 집계)")
print("="*78)

from collections import Counter

def top_yh_words(df, v, t, top=25):
    sub = df[(df['version']==v) & (df['type']==t)].copy()
    if len(sub)==0:
        return []
    sub['yh_context'] = sub['content_s'].apply(lambda t_: extract_contexts(t_, YEONGHYE_REFS))
    sub = sub[sub['yh_context'].str.len() > 0]
    if len(sub)==0:
        return []
    # 각 리뷰의 영혜 주변 맥락을 모두 합쳐서 단어 카운트
    all_ctx = ' '.join(sub['yh_context'])
    # 중국어 2글자 단어 기반 빈도
    import jieba3
    j = jieba3.jieba3()
    tokens = j.cut_text(all_ctx)
    cnt = Counter(w for w in tokens if len(w) >= 2 and not w.isdigit() and not any(c.isascii() for c in w))
    return cnt.most_common(top)

for v in ['2013','2016','2021']:
    for t in ['장평']:  # 장평이 N 많으니 장평 중심
        print(f"\n[{v}판 {t}] 영혜 주변 ±20자 TopN 명사·동사 (jieba 토큰)")
        for w, n in top_yh_words(corpus[corpus['date']>=PAIR_B_START], v, t):
            print(f"  {w:10s} {n}")

# 저장
pair_A.to_pickle(OUT/'corpus_yh_pair_A.pkl')
pair_B.to_pickle(OUT/'corpus_yh_pair_B.pkl')
print(f"\n저장: {OUT}/corpus_yh_*.pkl")
