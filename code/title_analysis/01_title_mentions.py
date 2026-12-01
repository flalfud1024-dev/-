"""
지표 ①: 제목 언급 리뷰 분석
키워드: 书名, 标题, 题目, 名字, 主义, 素, 翻译 등
출력: 판본별 건수·비율, χ² 검정, 공감수 상위 발췌
"""
import pandas as pd
from pathlib import Path
from scipy.stats import chi2_contingency

OUT = Path("/home/user/-/data/title_analysis")
corpus = pd.read_pickle(OUT / 'corpus.pkl')

# 제목 관련 키워드 (연역)
TITLE_KW = {
    '제목_표지':    ['书名', '标题', '题目', '叫《素食', '《素食主义者》', '《素食者》'],
    '主义_언급':    ['主义'],
    '素_언급':      ['素食', '吃素', '素颜', '朴素', '素而', '素食主义', '素食者'],
    '번역_언급':    ['翻译', '译本', '译文', '胡椒筒', '千日', '天一', '译者', '翻译家'],
    '미적_거리':    ['以为', '没想到', '误导', '原来不是', '原以为', '本以为',
                     '出乎意料', '意外', '出人意料', '意想不到'],
}

def has(text, kws): return any(kw in text for kw in kws)
def hits_in(text, kws): return [kw for kw in kws if kw in text]

for cat, kws in TITLE_KW.items():
    corpus[f'has_{cat}'] = corpus['content'].apply(lambda t: has(t, kws))
    corpus[f'hits_{cat}'] = corpus['content'].apply(lambda t: hits_in(t, kws))

corpus['has_any_title'] = corpus[[f'has_{c}' for c in ['제목_표지','主义_언급','素_언급','번역_언급']]].any(axis=1)

print("="*78)
print(" 지표 ① 제목 언급 · ② 미적 거리 분석")
print("="*78)

# 판본·유형별 비율
print("\n[A] 범주별 언급 비율 (% of each cell)")
print("-"*78)
rows = []
for t in ['단평', '장평']:
    for v in ['2013', '2016', '2021']:
        sub = corpus[(corpus['type']==t) & (corpus['version']==v)]
        N = len(sub)
        if N==0: continue
        row = {'type':t, 'version':v, 'N':N}
        for cat in TITLE_KW:
            n = sub[f'has_{cat}'].sum()
            row[cat] = f"{n} ({n/N*100:.1f}%)"
        row['제목전반(OR)'] = f"{sub['has_any_title'].sum()} ({sub['has_any_title'].mean()*100:.1f}%)"
        rows.append(row)
summary = pd.DataFrame(rows)
print(summary.to_string(index=False))
summary.to_csv(OUT/'ind01_mentions_summary.csv', index=False)

# χ² 비교쌍
print(f"\n[B] 비교쌍 χ² 검정 (단평 기준 - N이 큰 쪽)")
print("-"*78)
print(f"{'비교':24s} {'지표':16s} {'쌍 A (번역가 통제)':28s} {'쌍 B (지역 통제)':28s}")
print("-"*78)

def chi2_cell(v1, v2, col, typ):
    a = corpus[(corpus['type']==typ) & (corpus['version']==v1)]
    b = corpus[(corpus['type']==typ) & (corpus['version']==v2)]
    tbl = [[a[col].sum(), (~a[col]).sum()],
           [b[col].sum(), (~b[col]).sum()]]
    chi2, p, _, _ = chi2_contingency(tbl)
    return a[col].mean()*100, b[col].mean()*100, chi2, p

for col_name, col in [('主义 언급','has_主义_언급'),
                       ('素 언급','has_素_언급'),
                       ('제목 직접','has_제목_표지'),
                       ('번역 언급','has_번역_언급'),
                       ('미적 거리','has_미적_거리'),
                       ('제목 전반','has_any_title')]:
    pa1, pb1, c1, p1 = chi2_cell('2013','2016', col, '단평')
    pa2, pb2, c2, p2 = chi2_cell('2013','2021', col, '단평')
    sig1 = '**' if p1<0.01 else '*' if p1<0.05 else ''
    sig2 = '**' if p2<0.01 else '*' if p2<0.05 else ''
    print(f"단평  {col_name:16s} 2013({pa1:4.1f}%) vs 2016({pb1:4.1f}%) χ²={c1:5.1f} p={p1:.4f}{sig1:3s} | 2013({pa2:4.1f}%) vs 2021({pb2:4.1f}%) χ²={c2:5.1f} p={p2:.4f}{sig2}")

print()
# 장평도 (N 작지만)
for col_name, col in [('主义 언급','has_主义_언급'),
                       ('素 언급','has_素_언급'),
                       ('미적 거리','has_미적_거리'),
                       ('제목 전반','has_any_title')]:
    pa1, pb1, c1, p1 = chi2_cell('2013','2016', col, '장평')
    pa2, pb2, c2, p2 = chi2_cell('2013','2021', col, '장평')
    sig1 = '**' if p1<0.01 else '*' if p1<0.05 else ''
    sig2 = '**' if p2<0.01 else '*' if p2<0.05 else ''
    print(f"장평  {col_name:16s} 2013({pa1:4.1f}%) vs 2016({pb1:4.1f}%) χ²={c1:5.1f} p={p1:.4f}{sig1:3s} | 2013({pa2:4.1f}%) vs 2021({pb2:4.1f}%) χ²={c2:5.1f} p={p2:.4f}{sig2}")

# 공감수 상위 발췌
print(f"\n[C] 제목/번역 언급 리뷰 발췌 (공감수 기준 상위 3편/판본·유형)")
print("-"*78)

mentioned = corpus[corpus['has_any_title']].copy()
mentioned['useful'] = pd.to_numeric(mentioned['useful'], errors='coerce').fillna(0)

for t in ['단평', '장평']:
    for v in ['2013', '2016', '2021']:
        sub = mentioned[(mentioned['type']==t) & (mentioned['version']==v)].sort_values('useful', ascending=False)
        print(f"\n### {t} {v} (전체 {len(sub)}건)")
        for i, row in sub.head(3).iterrows():
            hits_all = []
            for cat in ['제목_표지','主义_언급','素_언급','번역_언급','미적_거리']:
                if row[f'has_{cat}']:
                    hits_all.extend(row[f'hits_{cat}'])
            content = row['content'].replace('\n',' ')
            if t=='단평':
                content = content[:200]
            else:
                content = content[:300]
            print(f"  [useful={int(row['useful'])} 별점={row['rating']} nobel={row['nobel_phase']}] 매칭={list(set(hits_all))}")
            print(f"    \"{content}\"")

# 저장
mentioned.to_csv(OUT / 'ind01_title_mentions.csv', index=False)
corpus.to_pickle(OUT / 'corpus_tagged.pkl')
print(f"\n저장: {OUT/'ind01_title_mentions.csv'} ({len(mentioned)}건)")
