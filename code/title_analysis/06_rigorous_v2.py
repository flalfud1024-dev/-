"""
엄밀 재계산 v2: 지도교수 피드백 세 지점 반영
1. Q2 직접 지표 추가 (제목 요소 ±30자 내 기대 붕괴 표현 공출현)
2. 쌍별 기간 공존 조정 (쌍 A: 2016~Nobel 이전, 쌍 B: 2021~Nobel 이전)
3. 主义(非者) 복합어 분리 (女性主义·女权主义·共产主义 등 먼저 제거)
"""
import pandas as pd
import numpy as np
import re
from pathlib import Path
from scipy.stats import fisher_exact

OUT = Path("/home/user/-/data/title_analysis")
corpus = pd.read_pickle(OUT / 'corpus.pkl')
corpus['date'] = pd.to_datetime(corpus['date'], errors='coerce')

# ==== Step 1. 쌍별 기간 설정 (공존 기간만) ====
NOBEL_CUT = pd.Timestamp('2024-10-10')
PAIR_A_START = pd.Timestamp('2016-01-01')  # 2016판 출간 후
PAIR_B_START = pd.Timestamp('2021-01-01')  # 2021판 출간 후

print("="*78)
print(" 엄밀 재계산 v2: 쌍별 기간 공존 조정")
print("="*78)

# 쌍 A 코퍼스: 2016-01-01 이후 ~ Nobel 이전
mask_A = (corpus['date'] >= PAIR_A_START) & (corpus['date'] < NOBEL_CUT) & (corpus['date'].notna())
pair_A_corpus = corpus[mask_A].copy()
# 쌍 B 코퍼스: 2021-01-01 이후 ~ Nobel 이전
mask_B = (corpus['date'] >= PAIR_B_START) & (corpus['date'] < NOBEL_CUT) & (corpus['date'].notna())
pair_B_corpus = corpus[mask_B].copy()

print(f"\n[쌍 A 기간: {PAIR_A_START.date()} ~ {NOBEL_CUT.date()}]")
print(pair_A_corpus.groupby(['type','version']).size().unstack(fill_value=0))
print(f"\n[쌍 B 기간: {PAIR_B_START.date()} ~ {NOBEL_CUT.date()}]")
print(pair_B_corpus.groupby(['type','version']).size().unstack(fill_value=0))

# ==== Step 2. 제목 문자열 제거 ====
TITLE_STRS = [
    '《素食主义者》', '《素食者》', '《素食》',
    '"素食主义者"', '"素食者"', "'素食主义者'", "'素食者'",
    '素食主义者', '素食者',
]
def strip_titles(t):
    for s in TITLE_STRS:
        t = t.replace(s, '  ')
    return t

for df in [pair_A_corpus, pair_B_corpus]:
    df['content_stripped'] = df['content'].apply(strip_titles)

# ==== Step 3. 어휘 정의 (복합 主义 분리) ====
COMPOUND_主义 = [
    '女性主义', '女权主义', '男性主义', '男权主义', '素食主义',
    '国家主义', '社会主义', '资本主义', '共产主义', '马克思主义',
    '人道主义', '自由主义', '民族主义', '个人主义', '利己主义',
    '利他主义', '完美主义', '现实主义', '理想主义', '浪漫主义',
    '形式主义', '机会主义', '乐观主义', '悲观主义', '虚无主义',
]

def has_standalone_主义(text):
    """복합어 '*主义'를 먼저 지우고, 남은 单独 主义가 있는지"""
    temp = text
    for c in COMPOUND_主义:
        temp = temp.replace(c, '  ')
    return '主义' in temp

# 어휘 사전 (binary 기준)
VOCAB_PATTERNS = {
    # 이념·입장
    '信念': r'信念', '理念': r'理念', '立场': r'立场', '坚持': r'坚持',
    '信仰': r'信仰', '教条': r'教条', '意识形态': r'意识形态',
    '观念': r'观念', '价值观': r'价值观', '思想': r'思想', '态度': r'态度',
    '抗议': r'抗议', '挑战': r'挑战', '反抗': r'反抗', '斗争': r'斗争',
    '抗争': r'抗争', '觉醒': r'觉醒', '觉悟': r'觉悟', '革命': r'革命',
    # 몸·상태
    '植物': r'植物', '身体': r'身体', '肉身': r'肉身', '骨头': r'骨头',
    '皮肤': r'皮肤', '吃素': r'吃素', '肉体': r'肉体', '生命': r'生命',
    '存在': r'存在', '树': r'树', '花': r'花', '血': r'血', '梦': r'梦',
    '绿': r'绿', '叶子': r'叶子', '纯粹': r'纯粹',
    '疯_단독': r'疯(?![狂子])',
    '病_단독': r'病(?![态人])',
    '疯狂': r'疯狂', '病态': r'病态',
    '精神_단독': r'精神(?!病)',
    '精神病': r'精神病',
    # 공적 담론
    '父权': r'父权', '男权': r'男权', '女性': r'女性',
    '女权': r'女权', '女性主义': r'女性主义',
    '家庭': r'家庭', '社会': r'社会', '婚姻': r'婚姻',
    '东亚': r'东亚', '压迫': r'压迫',
    # 미적 거리
    '以为': r'以为', '没想到': r'没想到', '原来': r'原来', '误导': r'误导',
}

CATEGORY = {}
for w in ['信念','理念','立场','坚持','信仰','教条','意识形态','观念','价值观',
          '思想','态度','抗议','挑战','反抗','斗争','抗争','觉醒','觉悟','革命',
          '主义_단독']:
    CATEGORY[w] = '이념'
for w in ['植物','身体','肉身','骨头','皮肤','吃素','肉体','生命','存在','树',
          '花','血','梦','绿','叶子','纯粹','疯_단독','病_단독','疯狂','病态',
          '精神_단독','精神病']:
    CATEGORY[w] = '몸·상태'
for w in ['父权','男权','女性','女权','女性主义','家庭','社会','婚姻','东亚','压迫']:
    CATEGORY[w] = '공적'
for w in ['以为','没想到','原来','误导']:
    CATEGORY[w] = '미적거리'

# ==== Step 4. Q2 직접 지표: 제목 요소 ±30자 내 기대 붕괴 공출현 ====
TITLE_REFS = [
    '《素食主义者》', '《素食者》',
    '素食主义者', '素食者',
    '书名', '标题', '题目',
]
DISTANCE_WORDS = ['以为', '没想到', '原来', '误导', '原以为', '本以为', '出乎意料']

def title_distance_cooccur(text, window=30):
    """제목 요소 ±30자 안에 기대 붕괴 표현이 함께 나오는지"""
    # content_stripped 가 아닌 original content 에서 검사
    for ref in TITLE_REFS:
        for m in re.finditer(re.escape(ref), text):
            s = max(0, m.start()-window)
            e = min(len(text), m.end()+window)
            ctx = text[s:e]
            for d in DISTANCE_WORDS:
                if d in ctx:
                    return True
    return False

def title_distance_examples(text, window=30, limit=1):
    """공출현 사례의 맥락을 반환 (최대 limit개)"""
    results = []
    for ref in TITLE_REFS:
        for m in re.finditer(re.escape(ref), text):
            s = max(0, m.start()-window)
            e = min(len(text), m.end()+window)
            ctx = text[s:e]
            for d in DISTANCE_WORDS:
                if d in ctx:
                    results.append(ctx)
                    if len(results) >= limit:
                        return results
    return results

# ==== Step 5. 각 코퍼스에 플래그 ====
for df in [pair_A_corpus, pair_B_corpus]:
    for label, pattern in VOCAB_PATTERNS.items():
        df[f'has_{label}'] = df['content_stripped'].apply(
            lambda t: bool(re.search(pattern, t)))
    df['has_主义_단독'] = df['content_stripped'].apply(has_standalone_主义)
    df['Q2_direct'] = df['content'].apply(title_distance_cooccur)  # 원 content 에서

# ==== Step 6. Q2 직접 지표 결과 ====
print("\n" + "="*78)
print(" [1] Q2 직접 지표: 제목 요소 ±30자 내 기대 붕괴 공출현 비율")
print("="*78)

def direct_report(df, typ, v1, v2, pair_name):
    a = df[(df['type']==typ) & (df['version']==v1)]
    b = df[(df['type']==typ) & (df['version']==v2)]
    Na, Nb = len(a), len(b)
    ya = int(a['Q2_direct'].sum())
    yb = int(b['Q2_direct'].sum())
    pa = ya/Na*100 if Na else 0
    pb = yb/Nb*100 if Nb else 0
    if Na >= 5 and Nb >= 5 and (ya+yb) >= 5:
        tbl = [[ya, Na-ya], [yb, Nb-yb]]
        _, p = fisher_exact(tbl)
        p_str = f"{p:.4f}"
    else:
        p_str = "N 부족"
    print(f"  {pair_name:20s} {typ}  {v1}: {ya}/{Na} ({pa:.1f}%)  |  {v2}: {yb}/{Nb} ({pb:.1f}%)  p={p_str}")
    return a[a['Q2_direct']], b[b['Q2_direct']]

print("\n[쌍 A 기간 - 공존 2016~Nobel 이전]")
dir_A_dan_v1, dir_A_dan_v2 = direct_report(pair_A_corpus, '단평', '2013', '2016', '쌍 A')
dir_A_jang_v1, dir_A_jang_v2 = direct_report(pair_A_corpus, '장평', '2013', '2016', '쌍 A')

print("\n[쌍 B 기간 - 공존 2021~Nobel 이전]")
dir_B_dan_v1, dir_B_dan_v2 = direct_report(pair_B_corpus, '단평', '2013', '2021', '쌍 B')
dir_B_jang_v1, dir_B_jang_v2 = direct_report(pair_B_corpus, '장평', '2013', '2021', '쌍 B')

# Q2 직접 지표 사례 저장
direct_samples = []
for df_name, df_hits in [('A_단평_2013', dir_A_dan_v1), ('A_단평_2016', dir_A_dan_v2),
                          ('A_장평_2013', dir_A_jang_v1), ('A_장평_2016', dir_A_jang_v2),
                          ('B_단평_2013', dir_B_dan_v1), ('B_단평_2021', dir_B_dan_v2),
                          ('B_장평_2013', dir_B_jang_v1), ('B_장평_2021', dir_B_jang_v2)]:
    for _, r in df_hits.iterrows():
        ctx_list = title_distance_examples(r['content'], window=30, limit=2)
        for ctx in ctx_list:
            direct_samples.append({
                'label': df_name, 'version': r['version'], 'type': r['type'],
                'date': r['date'], 'useful': r['useful'], 'rating': r['rating'],
                'context': ctx,
                'content': r['content'][:300]
            })

print(f"\n  → Q2 직접 지표 공출현 사례 {len(direct_samples)}건 추출됨")

# ==== Step 7. 어휘 분포 Fisher + FDR ====
all_vocab_labels = list(VOCAB_PATTERNS.keys()) + ['主义_단독']

def fisher_pair(df, v1, v2, typ):
    a = df[(df['type']==typ) & (df['version']==v1)]
    b = df[(df['type']==typ) & (df['version']==v2)]
    Na, Nb = len(a), len(b)
    if Na < 5 or Nb < 5:
        return None, Na, Nb
    results = []
    for label in all_vocab_labels:
        col = f'has_{label}'
        if col not in a.columns:
            continue
        ya = int(a[col].sum())
        yb = int(b[col].sum())
        if ya + yb < 5:
            continue
        tbl = [[ya, Na-ya], [yb, Nb-yb]]
        odds, p = fisher_exact(tbl)
        pa, pb = ya/Na, yb/Nb
        results.append({
            'vocab': label, 'category': CATEGORY.get(label, '?'),
            'n_v1': ya, 'pct_v1': pa*100,
            'n_v2': yb, 'pct_v2': pb*100,
            'odds_ratio': odds, 'p_raw': p,
            'direction': f'↑{v1}' if pa > pb else f'↑{v2}',
        })
    df_r = pd.DataFrame(results)
    if len(df_r)==0:
        return df_r, Na, Nb
    df_r = df_r.sort_values('p_raw').reset_index(drop=True)
    df_r['rank'] = df_r.index + 1
    m = len(df_r)
    df_r['p_bh'] = (df_r['p_raw'] * m / df_r['rank']).clip(upper=1)
    df_r['p_bh'] = df_r['p_bh'][::-1].cummin()[::-1]
    df_r['sig_q05'] = df_r['p_bh'] < 0.05
    df_r['sig_q10'] = df_r['p_bh'] < 0.10
    return df_r, Na, Nb

def report_sig(df, Na, Nb, label, v1, v2):
    print(f"\n### {label}  (N: {v1}={Na}, {v2}={Nb})")
    if df is None:
        print("  ❌ N 부족")
        return
    sig = df[df['sig_q10']].sort_values('p_raw')
    if len(sig)==0:
        print("  ❌ FDR q<0.10 통과 어휘 없음")
        return
    for _, r in sig.iterrows():
        marker = '**' if r['sig_q05'] else '*'
        print(f"  {r['vocab']:14s} [{r['category']:5s}]  "
              f"{v1} {r['pct_v1']:5.1f}%({r['n_v1']:3d})   "
              f"{v2} {r['pct_v2']:5.1f}%({r['n_v2']:3d})   "
              f"OR={r['odds_ratio']:5.2f}  p={r['p_raw']:.4f}  q={r['p_bh']:.3f} {marker}  {r['direction']}")

print("\n" + "="*78)
print(" [2] 어휘 분포 (기간 공존 적용, 主义 복합어 분리, 제목 문자열 제거)")
print("="*78)

A_dan, NA1d, NA2d = fisher_pair(pair_A_corpus, '2013', '2016', '단평')
A_jang, NA1j, NA2j = fisher_pair(pair_A_corpus, '2013', '2016', '장평')
B_dan, NB1d, NB2d = fisher_pair(pair_B_corpus, '2013', '2021', '단평')
B_jang, NB1j, NB2j = fisher_pair(pair_B_corpus, '2013', '2021', '장평')

print("\n--- 쌍 A: 2013 vs 2016 (번역가 통제 - 천일 2013 vs 천일 2016 개역) ---")
report_sig(A_dan, NA1d, NA2d, '단평', '2013', '2016')
report_sig(A_jang, NA1j, NA2j, '장평', '2013', '2016')

print("\n--- 쌍 B: 2013 vs 2021 (지역 통제 - 대륙 vs 대륙) ---")
report_sig(B_dan, NB1d, NB2d, '단평', '2013', '2021')
report_sig(B_jang, NB1j, NB2j, '장평', '2013', '2021')

# ==== Step 8. 교차 ====
print("\n" + "="*78)
print(" [3] 두 쌍 모두 FDR 통과 + 같은 방향 (제목 효과의 간접 증거)")
print("="*78)

def cross_check(dfA, dfB, typ, v2A='2016', v2B='2021'):
    if dfA is None or dfB is None or len(dfA)==0 or len(dfB)==0:
        return []
    mA = dfA.set_index('vocab')
    mB = dfB.set_index('vocab')
    hits = []
    for v in set(mA.index) & set(mB.index):
        rA = mA.loc[v]
        rB = mB.loc[v]
        if not (rA['sig_q10'] and rB['sig_q10']):
            continue
        A_2013_higher = rA['pct_v1'] > rA['pct_v2']
        B_2013_higher = rB['pct_v1'] > rB['pct_v2']
        if A_2013_higher != B_2013_higher:
            continue
        hits.append({
            'vocab': v, 'category': rA['category'], 'type': typ,
            'who_higher': '2013' if A_2013_higher else '2016·2021',
            'A_q': rA['p_bh'], 'B_q': rB['p_bh'],
            'A_pct_v1': rA['pct_v1'], 'A_pct_v2': rA['pct_v2'],
            'B_pct_v1': rB['pct_v1'], 'B_pct_v2': rB['pct_v2'],
        })
    return hits

cross_dan = cross_check(A_dan, B_dan, '단평')
cross_jang = cross_check(A_jang, B_jang, '장평')

def print_cross(hits, typ):
    print(f"\n### {typ} — 두 쌍 공통 FDR 통과")
    if not hits:
        print("  (없음)")
        return
    for h in hits:
        print(f"  {h['vocab']:14s} [{h['category']:5s}] {h['who_higher']:10s}  "
              f"A(2013·2016): {h['A_pct_v1']:5.1f}·{h['A_pct_v2']:5.1f} q={h['A_q']:.3f}    "
              f"B(2013·2021): {h['B_pct_v1']:5.1f}·{h['B_pct_v2']:5.1f} q={h['B_q']:.3f}")

print_cross(cross_dan, '단평')
print_cross(cross_jang, '장평')

# 저장
pd.DataFrame(direct_samples).to_csv(OUT/'v2_Q2_direct_samples.csv', index=False)
if A_dan is not None: A_dan.to_csv(OUT/'v2_A_단평.csv', index=False)
if A_jang is not None: A_jang.to_csv(OUT/'v2_A_장평.csv', index=False)
if B_dan is not None: B_dan.to_csv(OUT/'v2_B_단평.csv', index=False)
if B_jang is not None: B_jang.to_csv(OUT/'v2_B_장평.csv', index=False)
pd.DataFrame(cross_dan + cross_jang).to_csv(OUT/'v2_cross_hits.csv', index=False)
pair_A_corpus.to_pickle(OUT/'corpus_pair_A.pkl')
pair_B_corpus.to_pickle(OUT/'corpus_pair_B.pkl')

print(f"\n저장: {OUT}/v2_*")
