"""
KWIC 콘코던스: 주요 어휘 ±25자 맥락 추출
- 主义, 素, 梦, 反抗, 父权, 女性, 诺贝尔 등
"""
import pandas as pd
import re
from pathlib import Path

OUT = Path("/home/user/-/data/title_analysis")
corpus = pd.read_pickle(OUT / 'corpus_full.pkl')

TARGETS = ['主义', '素', '梦', '反抗', '父权', '男权', '女性', '诺贝尔',
           '植物', '疯', '以为', '原来']
WINDOW = 25

def kwic(text, target, win=WINDOW):
    """한 텍스트에서 target 주변 ±win자 맥락 모두 반환"""
    hits = []
    for m in re.finditer(re.escape(target), text):
        s = max(0, m.start()-win)
        e = min(len(text), m.end()+win)
        left = text[s:m.start()]
        right = text[m.end():e]
        hits.append((left, target, right))
    return hits

# 어휘별 KWIC 수집
all_kwic = []
for v in ['2013', '2016', '2021']:
    for t in ['단평', '장평']:
        sub = corpus[(corpus['version']==v) & (corpus['type']==t)]
        for _, row in sub.iterrows():
            content = row['content']
            for tgt in TARGETS:
                for left, kw, right in kwic(content, tgt):
                    all_kwic.append({
                        'version': v, 'type': t,
                        'target': tgt,
                        'left': left, 'kw': kw, 'right': right,
                        'doc_id': row['doc_id'],
                        'useful': row['useful'],
                        'rating': row['rating']
                    })

kwic_df = pd.DataFrame(all_kwic)
kwic_df.to_csv(OUT / 'ind05_kwic.csv', index=False)
print(f"KWIC 레코드 {len(kwic_df)}건 저장")

# 타겟별 판본간 분포
print("\n[A] 타겟 어휘별 판본간 출현 분포 (코퍼스 전체)")
print("-"*78)
dist = kwic_df.groupby(['target','version','type']).size().unstack(fill_value=0)
print(dist)

# 주요 타겟 샘플 보기 (주의: 대량 데이터)
print(f"\n[B] 주요 KWIC 샘플 (판본·유형별 각 3건)")
print("-"*78)
for tgt in ['主义', '素', '反抗', '以为']:
    print(f"\n### 「{tgt}」")
    for v in ['2013', '2016', '2021']:
        for t in ['단평']:
            sub = kwic_df[(kwic_df['target']==tgt) & (kwic_df['version']==v) & (kwic_df['type']==t)]
            sub = sub.sort_values('useful', ascending=False)
            if len(sub)==0: continue
            print(f"  [{t} {v}] (총 {len(sub)}건, 상위 2)")
            for _, r in sub.head(2).iterrows():
                print(f"    ...{r['left']}『{r['kw']}』{r['right']}...")
