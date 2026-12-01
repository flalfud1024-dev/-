"""
지표 ③: 이념 계열 vs 몸·존재 계열 어휘 분포
- 연역: 문서 전제 어휘 묶음
- 귀납: TF-IDF 특징어 상위에서 확장
- 수량 불균형 대응: 상대 빈도 + Log-Odds Ratio
"""
import pandas as pd
import numpy as np
from pathlib import Path
from collections import Counter
from scipy.stats import chi2_contingency
import jieba3

OUT = Path("/home/user/-/data/title_analysis")
corpus = pd.read_pickle(OUT / 'corpus_tagged.pkl')

# 연역 어휘 묶음 (문서 전제 기반)
IDEOLOGY = ['信念', '理念', '反抗', '主义', '立场', '坚持', '信仰', '教条',
            '思想', '态度', '抗议', '挑战', '意识形态', '观念', '价值观',
            '精神', '斗争', '抗争', '觉醒', '觉悟', '革命', '意识']

BODY_EXISTENCE = ['植物', '身体', '纯粹', '素', '肉身', '骨头', '皮肤',
                  '吃素', '变成树', '肉体', '生命', '存在', '树', '花',
                  '血', '梦', '疯', '疯狂', '病', '病态', '精神病',
                  '绿', '叶子', '光合作用']

def count_hits(text, kws):
    return sum(text.count(kw) for kw in kws)

corpus['n_ideo'] = corpus['content'].apply(lambda t: count_hits(t, IDEOLOGY))
corpus['n_body'] = corpus['content'].apply(lambda t: count_hits(t, BODY_EXISTENCE))
corpus['has_ideo'] = corpus['n_ideo'] > 0
corpus['has_body'] = corpus['n_body'] > 0

print("="*78)
print(" 지표 ③ 어휘 분포 분석 (연역)")
print("="*78)

# [A] 리뷰당 평균 출현 (normalized by content length)
print("\n[A] 리뷰당 어휘 출현 평균 (정규화: 글자수)")
print("-"*78)
corpus['ideo_rate'] = corpus['n_ideo'] / (corpus['content_len']+1) * 1000  # per 1000 chars
corpus['body_rate'] = corpus['n_body'] / (corpus['content_len']+1) * 1000
rate = corpus.groupby(['type','version'])[['ideo_rate','body_rate','n_ideo','n_body']].mean().round(3)
print(rate)

# [B] 언급 리뷰 비율
print("\n[B] 어휘 묶음 1회 이상 언급 비율")
print("-"*78)
pct_tbl = corpus.groupby(['type','version']).agg(
    N=('doc_id','count'),
    pct_ideo=('has_ideo', lambda x: f"{x.sum()} ({x.mean()*100:.1f}%)"),
    pct_body=('has_body', lambda x: f"{x.sum()} ({x.mean()*100:.1f}%)"),
).reset_index()
print(pct_tbl.to_string(index=False))

# [C] 상대 비율 (Body : Ideology ratio)
print("\n[C] 몸·존재 vs 이념 상대 비율 (리뷰당 평균 출현 횟수)")
print("-"*78)
ratio = corpus.groupby(['type','version']).agg(
    N=('doc_id','count'),
    tot_ideo=('n_ideo','sum'),
    tot_body=('n_body','sum')
).reset_index()
ratio['per_doc_ideo'] = ratio['tot_ideo']/ratio['N']
ratio['per_doc_body'] = ratio['tot_body']/ratio['N']
ratio['body_ideo_ratio'] = ratio['tot_body']/ratio['tot_ideo'].replace(0, np.nan)
print(ratio.round(3).to_string(index=False))

# [D] Log-Odds Ratio (판본 특이도)
print("\n[D] Log-Odds Ratio: 판본간 어휘 특이도 (단평·장평 통합)")
print("-"*78)
print("양수 = 전자가 더 많이 사용 / 음수 = 후자가 더 많이 사용")

def log_odds(v1, v2, kws, typ=None):
    """Monroe et al. (2008) 간이 log-odds, 평활 상수 0.5"""
    d1 = corpus[(corpus['version']==v1) & (corpus['type']==typ)] if typ else corpus[corpus['version']==v1]
    d2 = corpus[(corpus['version']==v2) & (corpus['type']==typ)] if typ else corpus[corpus['version']==v2]
    results = []
    for kw in kws:
        y_i = sum(d1['content'].str.count(kw))
        y_j = sum(d2['content'].str.count(kw))
        n_i = d1['content_len'].sum()
        n_j = d2['content_len'].sum()
        if y_i + y_j < 5: continue
        # Log-odds with uninformative prior
        a = y_i + 0.5
        b = n_i - y_i + 0.5
        c = y_j + 0.5
        d = n_j - y_j + 0.5
        lo = np.log((a/b)/(c/d))
        var = 1/a + 1/b + 1/c + 1/d
        z = lo / np.sqrt(var)
        results.append((kw, y_i, y_j, lo, z))
    return results

print("\n### 쌍 A: 2013 vs 2016 (번역가 통제) - 단평")
print(f"{'어휘':10s} {'2013':>6s} {'2016':>6s} {'LogOdds':>10s} {'z':>6s}  signal")
lo_a = log_odds('2013', '2016', IDEOLOGY + BODY_EXISTENCE, '단평')
for kw, a, b, lo, z in sorted(lo_a, key=lambda x: -abs(x[4]))[:15]:
    sig = '**' if abs(z)>2.58 else '*' if abs(z)>1.96 else ''
    cat = 'IDEO' if kw in IDEOLOGY else 'BODY'
    print(f"{kw:10s} {a:>6d} {b:>6d} {lo:>+10.3f} {z:>+6.2f}  {cat} {sig}")

print("\n### 쌍 B: 2013 vs 2021 (지역 통제) - 단평")
print(f"{'어휘':10s} {'2013':>6s} {'2021':>6s} {'LogOdds':>10s} {'z':>6s}  signal")
lo_b = log_odds('2013', '2021', IDEOLOGY + BODY_EXISTENCE, '단평')
for kw, a, b, lo, z in sorted(lo_b, key=lambda x: -abs(x[4]))[:15]:
    sig = '**' if abs(z)>2.58 else '*' if abs(z)>1.96 else ''
    cat = 'IDEO' if kw in IDEOLOGY else 'BODY'
    print(f"{kw:10s} {a:>6d} {b:>6d} {lo:>+10.3f} {z:>+6.2f}  {cat} {sig}")

print("\n### 쌍 A': 2013 vs 2016 (번역가 통제) - 장평")
print(f"{'어휘':10s} {'2013':>6s} {'2016':>6s} {'LogOdds':>10s} {'z':>6s}  signal")
lo_a2 = log_odds('2013', '2016', IDEOLOGY + BODY_EXISTENCE, '장평')
for kw, a, b, lo, z in sorted(lo_a2, key=lambda x: -abs(x[4]))[:15]:
    sig = '**' if abs(z)>2.58 else '*' if abs(z)>1.96 else ''
    cat = 'IDEO' if kw in IDEOLOGY else 'BODY'
    print(f"{kw:10s} {a:>6d} {b:>6d} {lo:>+10.3f} {z:>+6.2f}  {cat} {sig}")

print("\n### 쌍 B': 2013 vs 2021 (지역 통제) - 장평")
print(f"{'어휘':10s} {'2013':>6s} {'2021':>6s} {'LogOdds':>10s} {'z':>6s}  signal")
lo_b2 = log_odds('2013', '2021', IDEOLOGY + BODY_EXISTENCE, '장평')
for kw, a, b, lo, z in sorted(lo_b2, key=lambda x: -abs(x[4]))[:15]:
    sig = '**' if abs(z)>2.58 else '*' if abs(z)>1.96 else ''
    cat = 'IDEO' if kw in IDEOLOGY else 'BODY'
    print(f"{kw:10s} {a:>6d} {b:>6d} {lo:>+10.3f} {z:>+6.2f}  {cat} {sig}")

# 결과 저장
pd.DataFrame(lo_a, columns=['kw','n_2013','n_2016','log_odds','z']).to_csv(OUT/'ind03_logodds_A_단평.csv', index=False)
pd.DataFrame(lo_b, columns=['kw','n_2013','n_2021','log_odds','z']).to_csv(OUT/'ind03_logodds_B_단평.csv', index=False)
pd.DataFrame(lo_a2, columns=['kw','n_2013','n_2016','log_odds','z']).to_csv(OUT/'ind03_logodds_A_장평.csv', index=False)
pd.DataFrame(lo_b2, columns=['kw','n_2013','n_2021','log_odds','z']).to_csv(OUT/'ind03_logodds_B_장평.csv', index=False)
corpus.to_pickle(OUT / 'corpus_vocab.pkl')

print(f"\n저장 완료")
