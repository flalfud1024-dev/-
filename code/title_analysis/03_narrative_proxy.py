"""
지표 ④: 내러티브 유형 proxy (양적 간접 지표)
- 존재론적 내러티브 proxy: 1인칭 대명사, 자기 경험 어휘
- 공적 내러티브 proxy: 사회·제도·시대 어휘
- 성수진(2022) 범주의 전면 코딩은 다음 질적 단계로 유보
"""
import pandas as pd
import numpy as np
from pathlib import Path
from scipy.stats import chi2_contingency

OUT = Path("/home/user/-/data/title_analysis")
corpus = pd.read_pickle(OUT / 'corpus_vocab.pkl')

# 존재론적 내러티브 proxy (개인 경험·감정·자기 투영)
ONTOLOGICAL = ['我', '自己', '我们', '我的', '我曾', '我也', '我是',
               '让我', '使我', '令我', '对我',
               '想起', '想到', '让我想', '觉得', '感觉', '感受',
               '经历', '经验', '身边', '身上', '自身']

# 공적 내러티브 proxy (사회·제도·시대 담론)
PUBLIC = ['社会', '时代', '父权', '父权制', '男权', '男权社会',
          '女性', '女权', '女权主义', '女性主义', '性别',
          '家庭', '家族', '婚姻', '制度', '文化',
          '东亚', '韩国', '中国', '韩国社会', '现代',
          '阶级', '资本', '权力', '压迫', '性暴力', '家暴']

# 문학·학술 내러티브 (개념적 내러티브 proxy)
CONCEPTUAL = ['小说', '文学', '作品', '叙事', '叙述', '隐喻', '意象',
              '象征', '主题', '文本', '诺贝尔', '布克', '获奖',
              '韩江', '作者', '作家', '阅读', '解读', '诠释']

def count_hits(text, kws):
    return sum(text.count(kw) for kw in kws)

corpus['n_onto'] = corpus['content'].apply(lambda t: count_hits(t, ONTOLOGICAL))
corpus['n_public'] = corpus['content'].apply(lambda t: count_hits(t, PUBLIC))
corpus['n_concept'] = corpus['content'].apply(lambda t: count_hits(t, CONCEPTUAL))

# 정규화 (per 1000 chars)
L = corpus['content_len']+1
corpus['onto_rate'] = corpus['n_onto']/L*1000
corpus['public_rate'] = corpus['n_public']/L*1000
corpus['concept_rate'] = corpus['n_concept']/L*1000

corpus['has_onto'] = corpus['n_onto'] > 0
corpus['has_public'] = corpus['n_public'] > 0
corpus['has_concept'] = corpus['n_concept'] > 0

print("="*78)
print(" 지표 ④ 내러티브 유형 proxy (양적 간접 지표)")
print("="*78)

# [A] 리뷰당 평균 어휘 출현 (정규화 per 1000 chars)
print("\n[A] 세 내러티브 proxy 어휘의 리뷰당 평균 출현 (per 1000 chars)")
print("-"*78)
rate_summary = corpus.groupby(['type','version'])[['onto_rate','public_rate','concept_rate']].mean().round(2)
rate_summary.columns = ['존재론적_proxy', '공적_proxy', '개념적_proxy']
print(rate_summary)

# [B] 1회 이상 언급 비율
print("\n[B] 각 내러티브 proxy 1회 이상 언급 비율")
print("-"*78)
rows = []
for t in ['단평', '장평']:
    for v in ['2013', '2016', '2021']:
        sub = corpus[(corpus['type']==t) & (corpus['version']==v)]
        if len(sub)==0: continue
        rows.append({
            'type': t, 'version': v, 'N': len(sub),
            '존재론적': f"{sub['has_onto'].sum()} ({sub['has_onto'].mean()*100:.1f}%)",
            '공적': f"{sub['has_public'].sum()} ({sub['has_public'].mean()*100:.1f}%)",
            '개념적': f"{sub['has_concept'].sum()} ({sub['has_concept'].mean()*100:.1f}%)",
        })
summary_df = pd.DataFrame(rows)
print(summary_df.to_string(index=False))

# [C] 공적 내러티브 세부 (어떤 공적 담론이 우세한가)
print("\n[C] 공적 내러티브 세부 어휘 분포 (상위 15개)")
print("-"*78)
for v in ['2013', '2016', '2021']:
    print(f"\n### 단평+장평 {v}")
    sub = corpus[corpus['version']==v]
    counts = {}
    for kw in PUBLIC:
        counts[kw] = int(sum(sub['content'].str.count(kw)))
    items = sorted(counts.items(), key=lambda x: -x[1])[:15]
    for kw, n in items:
        if n == 0: continue
        print(f"  {kw:10s} {n:5d}")

# [D] 존재론적-공적 비율 (어떤 내러티브로 기울어졌는가)
print("\n[D] 존재론적 : 공적 : 개념적 비율 (리뷰당 평균 출현, per 1000 chars)")
print("-"*78)
print(f"{'type':4s} {'version':8s} {'존재론':>8s} {'공적':>8s} {'개념적':>8s}  →  경향")
for t in ['단평', '장평']:
    for v in ['2013', '2016', '2021']:
        sub = corpus[(corpus['type']==t) & (corpus['version']==v)]
        if len(sub)==0: continue
        o = sub['onto_rate'].mean()
        p = sub['public_rate'].mean()
        c = sub['concept_rate'].mean()
        max_name = ['존재론적','공적','개념적'][np.argmax([o,p,c])]
        print(f"{t:4s} {v:8s} {o:>8.2f} {p:>8.2f} {c:>8.2f}  →  {max_name} 우세")

# [E] 비교쌍 χ² (공적 내러티브 핵심 어휘)
print("\n[E] 비교쌍 χ² 검정: 핵심 공적 담론 어휘")
print("-"*78)

def chi2_kw(v1, v2, kw, typ):
    """한 어휘 출현/비출현 비율 χ²"""
    corpus['tmp'] = corpus['content'].str.contains(kw, na=False)
    a = corpus[(corpus['type']==typ) & (corpus['version']==v1)]
    b = corpus[(corpus['type']==typ) & (corpus['version']==v2)]
    tbl = [[a['tmp'].sum(), (~a['tmp']).sum()],
           [b['tmp'].sum(), (~b['tmp']).sum()]]
    chi2, p, _, _ = chi2_contingency(tbl)
    return a['tmp'].mean()*100, b['tmp'].mean()*100, p

key_public = ['父权', '女性', '女权', '东亚', '韩国', '家庭', '社会', '男权', '父权制']
for typ in ['단평', '장평']:
    print(f"\n### {typ}")
    print(f"{'어휘':10s} {'쌍 A: 2013 vs 2016':30s} {'쌍 B: 2013 vs 2021':30s}")
    for kw in key_public:
        try:
            p1a, p2a, pA = chi2_kw('2013','2016', kw, typ)
            p1b, p2b, pB = chi2_kw('2013','2021', kw, typ)
            sA = '**' if pA<0.01 else '*' if pA<0.05 else ''
            sB = '**' if pB<0.01 else '*' if pB<0.05 else ''
            print(f"{kw:10s} {p1a:5.1f}% vs {p2a:5.1f}% p={pA:.3f}{sA:3s}   {p1b:5.1f}% vs {p2b:5.1f}% p={pB:.3f}{sB}")
        except:
            pass

summary_df.to_csv(OUT/'ind04_narrative_summary.csv', index=False)
corpus.to_pickle(OUT / 'corpus_full.pkl')
print(f"\n저장 완료")
