"""
엄밀 재계산: Q2에 밀착 — "두 제목은 독자에게 서로 다른 기대지평을 형성했는가"
수정 사항:
  1. Pre-Nobel 리뷰만 (시기 통제: 2024-10-10 이전)
  2. 제목 문자열 제거 후 집계
  3. 정규식 lookahead로 부분 매칭 분리 (精神(?!病), 主义(?!者) 등)
  4. BH-FDR 다중비교 보정 (q<0.10)
  5. 쌍 A(번역가 통제: 2013-2016) × 쌍 B(지역 통제: 2013-2021) 교차 확인
     → 두 쌍 모두 같은 방향 FDR 통과 → 제목 효과의 간접 증거
"""
import pandas as pd
import numpy as np
import re
from pathlib import Path
from scipy.stats import fisher_exact

OUT = Path("/home/user/-/data/title_analysis")
corpus = pd.read_pickle(OUT / 'corpus.pkl')

# Step 1. Pre-Nobel만
pre = corpus[corpus['nobel_phase']=='pre'].copy()
print("="*78)
print(" 엄밀 재계산: Pre-Nobel 코퍼스 (Q2 겨냥)")
print("="*78)
pre_summary = pre.groupby(['type','version']).size().unstack(fill_value=0)
print(pre_summary)

# Step 2. 제목 문자열 제거
TITLE_STRS = [
    '《素食主义者》', '《素食者》', '《素食》',
    '"素食主义者"', '"素食者"', "'素食主义者'", "'素食者'",
    '素食主义者', '素食者',
]
def strip_titles(t):
    for s in TITLE_STRS:
        t = t.replace(s, '  ')
    return t

pre['content_stripped'] = pre['content'].apply(strip_titles)

# Step 3. 어휘 정의
VOCAB = {
    # 이념·입장 계열
    '信念': r'信念', '理念': r'理念', '立场': r'立场', '坚持': r'坚持',
    '信仰': r'信仰', '教条': r'教条', '意识形态': r'意识形态',
    '观念': r'观念', '价值观': r'价值观', '思想': r'思想', '态度': r'态度',
    '抗议': r'抗议', '挑战': r'挑战', '反抗': r'反抗', '斗争': r'斗争',
    '抗争': r'抗争', '觉醒': r'觉醒', '觉悟': r'觉悟', '革命': r'革命',
    '主义(非者)': r'主义(?!者)',
    # 몸·상태 계열
    '植物': r'植物', '身体': r'身体', '肉身': r'肉身', '骨头': r'骨头',
    '皮肤': r'皮肤', '吃素': r'吃素', '肉体': r'肉体', '生命': r'生命',
    '存在': r'存在', '树': r'树', '花': r'花', '血': r'血', '梦': r'梦',
    '绿': r'绿', '叶子': r'叶子', '纯粹': r'纯粹',
    '疯(단독)': r'疯(?![狂子])', '病(단독)': r'病(?![态人])',
    '疯狂': r'疯狂', '病态': r'病态',
    '精神(非병)': r'精神(?!病)', '精神병': r'精神病',
    # 공적 담론
    '父权': r'父权', '男权': r'男权', '女性': r'女性', '女权': r'女权',
    '女性主义': r'女性主义', '家庭': r'家庭', '社会': r'社会',
    '婚姻': r'婚姻', '东亚': r'东亚', '压迫': r'压迫',
    # 미적 거리
    '以为': r'以为', '没想到': r'没想到', '原来': r'原来', '误导': r'误导',
}

IDEOLOGY = {'信念','理念','立场','坚持','信仰','教条','意识形态','观念','价值观',
            '思想','态度','抗议','挑战','反抗','斗争','抗争','觉醒','觉悟','革命','主义(非者)'}
BODY = {'植物','身体','肉身','骨头','皮肤','吃素','肉体','生命','存在','树','花','血','梦',
        '绿','叶子','纯粹','疯(단독)','병(단독)','疯狂','病态','精神(非병)','精神병',
        '疯(단독)','病(단독)','精神(非병)','精神병'}
BODY = {'植物','身体','肉身','骨头','皮肤','吃素','肉体','生命','存在','树','花','血','梦',
        '绿','叶子','纯粹','疯(단독)','病(단독)','疯狂','病态','精神(非병)','精神병'}
PUBLIC = {'父权','男权','女性','女权','女性主义','家庭','社会','婚姻','东亚','压迫'}
DISTANCE = {'以为','没想到','原来','误导'}

def get_cat(w):
    if w in IDEOLOGY: return '이념'
    if w in BODY: return '몸·상태'
    if w in PUBLIC: return '공적'
    if w in DISTANCE: return '미적거리'
    return '?'

# Step 4. 리뷰별 어휘 플래그 (per-review binary, per-doc 밀도 아님)
for label, pattern in VOCAB.items():
    pre[f'has_{label}'] = pre['content_stripped'].apply(
        lambda t: bool(re.search(pattern, t)))

# Step 5. Fisher's exact + BH-FDR
def fisher_pair(v1, v2, typ, vocab_labels):
    a = pre[(pre['type']==typ) & (pre['version']==v1)]
    b = pre[(pre['type']==typ) & (pre['version']==v2)]
    Na, Nb = len(a), len(b)
    if Na < 5 or Nb < 5:
        return None, Na, Nb
    results = []
    for label in vocab_labels:
        col = f'has_{label}'
        ya = int(a[col].sum())
        yb = int(b[col].sum())
        if ya + yb < 5:
            continue
        tbl = [[ya, Na-ya], [yb, Nb-yb]]
        odds, p = fisher_exact(tbl)
        pa = ya/Na
        pb = yb/Nb
        results.append({
            'vocab': label, 'category': get_cat(label),
            'n_v1': ya, 'pct_v1': pa*100,
            'n_v2': yb, 'pct_v2': pb*100,
            'odds_ratio': odds, 'p_raw': p,
            'direction': f'↑{v1}' if pa > pb else f'↑{v2}',
        })
    df = pd.DataFrame(results)
    if len(df)==0:
        return df, Na, Nb
    df = df.sort_values('p_raw').reset_index(drop=True)
    df['rank'] = df.index + 1
    m = len(df)
    df['p_bh'] = (df['p_raw'] * m / df['rank']).clip(upper=1)
    df['p_bh'] = df['p_bh'][::-1].cummin()[::-1]
    df['sig_q05'] = df['p_bh'] < 0.05
    df['sig_q10'] = df['p_bh'] < 0.10
    return df, Na, Nb

all_vocab = list(VOCAB.keys())

def report(df, Na, Nb, label, v1, v2):
    print(f"\n### {label}  (N: {v1}={Na}, {v2}={Nb})")
    if df is None:
        print("  ❌ N 부족")
        return
    sig = df[df['sig_q10']].sort_values('p_raw')
    if len(sig)==0:
        print("  ❌ FDR q<0.10 통과 어휘 없음")
        return
    print(f"  {'어휘':14s} {'범주':7s} {v1:>14s}   {v2:>14s}    OR     p     q")
    for _, r in sig.iterrows():
        marker = '**' if r['sig_q05'] else '*'
        print(f"  {r['vocab']:14s} [{r['category']:5s}]  "
              f"{r['pct_v1']:5.1f}%({r['n_v1']:3d})   {r['pct_v2']:5.1f}%({r['n_v2']:3d})   "
              f"{r['odds_ratio']:5.2f}  {r['p_raw']:.4f}  {r['p_bh']:.3f} {marker}  {r['direction']}")

pairA_dan, NAd1, NAd2 = fisher_pair('2013','2016','단평', all_vocab)
pairA_jang, NAj1, NAj2 = fisher_pair('2013','2016','장평', all_vocab)
pairB_dan, NBd1, NBd2 = fisher_pair('2013','2021','단평', all_vocab)
pairB_jang, NBj1, NBj2 = fisher_pair('2013','2021','장평', all_vocab)

print("\n" + "="*78)
print(" [A] 쌍 A: 2013 vs 2016 (번역가 통제: 천일 → 천일 개역)")
print("="*78)
report(pairA_dan, NAd1, NAd2, '단평 쌍 A', '2013', '2016')
report(pairA_jang, NAj1, NAj2, '장평 쌍 A', '2013', '2016')

print("\n" + "="*78)
print(" [B] 쌍 B: 2013 vs 2021 (지역 통제: 대륙 → 대륙, 번역가 다름)")
print("="*78)
report(pairB_dan, NBd1, NBd2, '단평 쌍 B', '2013', '2021')
report(pairB_jang, NBj1, NBj2, '장평 쌍 B', '2013', '2021')

# Step 6. 교차 확인: 두 쌍 모두에서 같은 방향으로 유의 → 제목 효과 증거
print("\n" + "="*78)
print(" [C] 두 쌍 모두 FDR 통과 + 같은 방향 (제목 효과의 간접 증거)")
print("="*78)

def cross_check(df_A, df_B, typ, v1_name='2013', v2A='2016', v2B='2021'):
    """두 쌍의 공통 유의 어휘 찾기.
    쌍 A는 2013 vs 2016이므로 'direction=↑2013'이 2013이 더 많다는 뜻.
    쌍 B는 2013 vs 2021로 같은 해석.
    """
    if df_A is None or df_B is None or len(df_A)==0 or len(df_B)==0:
        return []
    mA = df_A.set_index('vocab')
    mB = df_B.set_index('vocab')
    common = set(mA.index) & set(mB.index)
    hits = []
    for v in common:
        rA = mA.loc[v]
        rB = mB.loc[v]
        if not (rA['sig_q10'] and rB['sig_q10']):
            continue
        # 두 쌍에서 2013이 '올라간다/내려간다'가 일치해야 함
        A_2013_higher = rA['pct_v1'] > rA['pct_v2']
        B_2013_higher = rB['pct_v1'] > rB['pct_v2']
        if A_2013_higher != B_2013_higher:
            continue
        hits.append({
            'vocab': v, 'category': rA['category'], 'type': typ,
            'who_higher': '2013' if A_2013_higher else '2016·2021',
            f'A_2013_pct': rA['pct_v1'], f'A_2016_pct': rA['pct_v2'], 'A_q': rA['p_bh'],
            f'B_2013_pct': rB['pct_v1'], f'B_2021_pct': rB['pct_v2'], 'B_q': rB['p_bh'],
        })
    return hits

cross_dan = cross_check(pairA_dan, pairB_dan, '단평')
cross_jang = cross_check(pairA_jang, pairB_jang, '장평')

def print_cross(hits, typ):
    print(f"\n### {typ} — 두 쌍 공통 FDR 통과")
    if not hits:
        print("  (없음)")
        return
    print(f"  {'어휘':14s} {'범주':7s} {'우세':10s}  A쌍(2013·2016 q)   B쌍(2013·2021 q)")
    for h in hits:
        print(f"  {h['vocab']:14s} [{h['category']:5s}] {h['who_higher']:10s}  "
              f"{h['A_2013_pct']:5.1f}·{h['A_2016_pct']:5.1f} q={h['A_q']:.3f}    "
              f"{h['B_2013_pct']:5.1f}·{h['B_2021_pct']:5.1f} q={h['B_q']:.3f}")

print_cross(cross_dan, '단평')
print_cross(cross_jang, '장평')

# 저장
if pairA_dan is not None: pairA_dan.to_csv(OUT/'rigorous_A_단평.csv', index=False)
if pairA_jang is not None: pairA_jang.to_csv(OUT/'rigorous_A_장평.csv', index=False)
if pairB_dan is not None: pairB_dan.to_csv(OUT/'rigorous_B_단평.csv', index=False)
if pairB_jang is not None: pairB_jang.to_csv(OUT/'rigorous_B_장평.csv', index=False)
pd.DataFrame(cross_dan + cross_jang).to_csv(OUT/'rigorous_cross_hits.csv', index=False)
pre.to_pickle(OUT/'corpus_pre_nobel.pkl')
print(f"\n저장 완료")
