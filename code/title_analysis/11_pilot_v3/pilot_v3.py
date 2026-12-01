"""
파일럿 v3.0: 저항(이념적/개인적) + 선택(주체성) + 이데올로기 축
사용자 2026-12-02 (2차) 재설계 반영.
v2.0 산출물은 보존, 본 v3는 병렬.
"""
import pandas as pd
import numpy as np
import re
import sys
from pathlib import Path
import jieba3

sys.path.insert(0, str(Path(__file__).parent))
from vocab_v3 import (
    ACTION, OPPONENT_INSTITUTION, OPPONENT_PERSONAL, IDEOLOGY_TERMS,
    SELF, PATHOLOGY, NEGATION, AMBIGUOUS,
    YEONGHYE_REFS_INITIAL, OTHER_VERSION_MARKERS,
    TITLE_STRS, COMPOUND_主义,
)

SEED = 42
NOBEL = pd.Timestamp('2024-10-10')
SENT_SPLIT = re.compile(r'[。！？；…\n]+')
NEG_SCOPE = 3
VALIDATION_N = 200
np.random.seed(SEED)

OUT = Path("/home/user/-/data/title_analysis/pilot_v3")
OUT.mkdir(parents=True, exist_ok=True)

corpus = pd.read_pickle("/home/user/-/data/title_analysis/corpus.pkl")
corpus['date'] = pd.to_datetime(corpus['date'], errors='coerce')
corpus['content'] = corpus['content'].fillna('').astype(str)

clean = corpus[corpus['version'].isin(['2013','2021'])].copy()
clean = clean[clean['date'].notna() & (clean['date'] < NOBEL)]
clean = clean.drop_duplicates(subset=['doc_id'])
clean = clean.drop_duplicates(subset=['username','content'])
clean['content_len'] = clean['content'].str.len()
clean = clean[((clean['type']=='장평') & (clean['content_len']>=200)) | (clean['type']=='단평')]

def detect_confusion(row):
    text = row['content']; v = row['version']; out = []
    for mk in OTHER_VERSION_MARKERS.values():
        for kw in mk:
            if kw in text:
                if v=='2013' and kw in OTHER_VERSION_MARKERS['2013_mentions']: continue
                if v=='2021' and kw in OTHER_VERSION_MARKERS['2021_mentions']: continue
                out.append(kw)
    return out
clean['confusion'] = clean.apply(detect_confusion, axis=1)
clean['has_confusion'] = clean['confusion'].apply(len) > 0
main = clean[~clean['has_confusion']].copy()

def strip_titles(t):
    for s in TITLE_STRS: t = t.replace(s, '  ')
    return t
main['content_s'] = main['content'].apply(strip_titles)

print("="*78)
print(" 표 1. 정제 후 N (v3.0)")
print("="*78)
tab1 = main.groupby(['version','type']).agg(
    N=('doc_id','count'), min_date=('date','min'), max_date=('date','max'),
    median_len=('content_len','median'),
).reset_index()
print(tab1.to_string(index=False))
tab1.to_csv(OUT/'tab1_N.csv', index=False)

YH_REFS = set(YEONGHYE_REFS_INITIAL)

def split_sentences(text):
    return [s.strip() for s in SENT_SPLIT.split(text) if s.strip()]

def has_yh(sent):
    return any(ref in sent for ref in YH_REFS)

tokenizer = jieba3.jieba3()

records = []
for _, row in main.iterrows():
    sents = split_sentences(row['content_s'])
    for i, sent in enumerate(sents):
        if not has_yh(sent): continue
        records.append({
            'doc_id': row['doc_id'], 'version': row['version'],
            'type': row['type'], 'date': row['date'],
            'useful': row['useful'], 'rating': row['rating'],
            'sent_idx': i, 'sent': sent,
            'prev_sent': sents[i-1] if i>0 else '',
            'next_sent': sents[i+1] if i<len(sents)-1 else '',
        })
sent_df = pd.DataFrame(records)
sent_df['sent_id'] = ['s3_' + str(i).zfill(6) for i in range(len(sent_df))]
print(f"\n영혜 문장: {len(sent_df)}건")

# 단독 主义 매치용: 토큰이 '主义'이면 1, 복합어 토큰 내부에 '主义'가 있어도 토큰 일치가 아니므로 미카운트
def classify(sent):
    tokens = tokenizer.cut_text(sent)
    tokset = tokens
    action_hits    = [t for t in tokset if t in ACTION]
    inst_hits      = [t for t in tokset if t in OPPONENT_INSTITUTION]
    pers_hits      = [t for t in tokset if t in OPPONENT_PERSONAL]
    ideo_term_hits = [t for t in tokset if t in IDEOLOGY_TERMS]
    # 단독 主义 토큰
    zhuyi_standalone = any(t == '主义' for t in tokset)
    self_hits = [t for t in tokset if t in SELF]
    path_hits = [t for t in tokset if t in PATHOLOGY]

    # 부정 표지
    negated_action = False
    if action_hits:
        for i, tok in enumerate(tokens):
            if tok in ACTION:
                start = max(0, i-NEG_SCOPE)
                if any(tokens[j] in NEGATION for j in range(start, i)):
                    negated_action = True; break

    has_action = len(action_hits) > 0
    has_inst = len(inst_hits) > 0
    has_pers = len(pers_hits) > 0
    has_path = len(path_hits) > 0
    has_ideo_term = (len(ideo_term_hits) > 0) or zhuyi_standalone

    # 분류
    if has_path and has_action:
        category = '혼합'
    elif has_path and not has_action:
        category = '병리'
    elif has_action and has_inst:
        # 저항(이념적 대상) 포함
        category = '저항_이념적_대상'  # 이 안에 저항_혼합 case 포함
    elif has_action and has_pers and not has_inst:
        category = '저항_개인적_대상'
    elif has_action and not has_inst and not has_pers:
        category = '선택_주체성'
    else:
        category = '기타'

    # 저항 하위 분기 세부
    rebel_both = has_action and has_inst and has_pers  # 두 하위 동시 포함
    rebel_inst_only = has_action and has_inst and not has_pers
    rebel_pers_only = has_action and has_pers and not has_inst

    # 이데올로기 축: 저항(이념적 대상) OR 이념 어휘 포함
    ideology_axis = (has_action and has_inst) or has_ideo_term

    confidence_high_subj = (category == '선택_주체성') and (len(self_hits) > 0)
    has_ambiguous = any(t in AMBIGUOUS for t in tokset)

    return {
        'tokens': '|'.join(tokens),
        'action_hits': ','.join(action_hits),
        'inst_hits': ','.join(inst_hits),
        'pers_hits': ','.join(pers_hits),
        'ideo_term_hits': ','.join(ideo_term_hits),
        'zhuyi_standalone': zhuyi_standalone,
        'self_hits': ','.join(self_hits),
        'path_hits': ','.join(path_hits),
        'category': category,
        'rebel_both': rebel_both,
        'rebel_inst_only': rebel_inst_only,
        'rebel_pers_only': rebel_pers_only,
        'ideology_axis': ideology_axis,
        'negated_action': negated_action,
        'confidence_high_subj': confidence_high_subj,
        'has_ambiguous': has_ambiguous,
    }

print("\n분류 중...")
cls = sent_df['sent'].apply(classify)
cls_df = pd.DataFrame(cls.tolist())
full = pd.concat([sent_df.reset_index(drop=True), cls_df.reset_index(drop=True)], axis=1)
full.to_csv(OUT/'classified_full_v3.csv', index=False)

# ─── 분류 분포 ───
print("\n[분류 분포, 참고 수치 — 검증 전 비교 분석 보고 금지]")
dist = full.groupby(['version','type','category']).size().unstack(fill_value=0)
print(dist)

# ─── 저항 세 가지 보고 (판본별, 유형별) ───
print("\n[저항 세 가지 보고 — 참고용]")
for v in ['2013','2021']:
    for t in ['단평','장평']:
        sub = full[(full['version']==v) & (full['type']==t)]
        N = len(sub)
        if N==0: continue
        rebel_inst = (sub['category']=='저항_이념적_대상').sum()  # 제도만 또는 제도+사람
        rebel_pers_only = (sub['category']=='저항_개인적_대상').sum()
        rebel_total = rebel_inst + rebel_pers_only
        print(f"  {v} {t} N={N}")
        print(f"    (1) 저항 전체 (이념적+개인적): {rebel_total}")
        print(f"    (2) 저항(이념적 대상) 포함: {rebel_inst}")
        print(f"        - 그 중 제도만: {int(sub['rebel_inst_only'].sum())}")
        print(f"        - 그 중 제도+사람 동시: {int(sub['rebel_both'].sum())}")
        print(f"    (3) 저항(개인적 대상)만: {rebel_pers_only}")

# ─── 이데올로기 축 ───
print("\n[이데올로기 축 집계 — 참고용]")
for v in ['2013','2021']:
    for t in ['단평','장평']:
        sub = full[(full['version']==v) & (full['type']==t)]
        N = len(sub)
        if N==0: continue
        ideo = sub['ideology_axis'].sum()
        choice = (sub['category']=='선택_주체성').sum()
        if (ideo+choice) > 0:
            ratio = ideo / (ideo + choice)
        else:
            ratio = float('nan')
        print(f"  {v} {t}: 이데올로기 축 {ideo}, 선택(주체성) {choice}, 핵심 비율 {ratio:.3f}")

# ─── 혼합 ───
mixed = full[full['category']=='혼합'].copy()
mixed[['sent_id','doc_id','version','type','date','sent','prev_sent','next_sent',
       'action_hits','inst_hits','pers_hits','path_hits','ideo_term_hits',
       'negated_action']].to_csv(OUT/'mixed_for_coding_v3.csv', index=False)
print(f"\n혼합 문장: {len(mixed)}건 → mixed_for_coding_v3.csv")

# ─── 검증 블라인드 (v3) ───
# 층: 판본 x [저항_이념적, 저항_개인적, 선택_주체성, 병리]
# 각 층에서 부정 표시 우선 + 나머지 균등, 총 200목표
strata = []
for v in ['2013','2021']:
    for cat in ['저항_이념적_대상','저항_개인적_대상','선택_주체성','병리']:
        sub = full[(full['version']==v)&(full['category']==cat)]
        strata.append((v,cat,sub))

rng = np.random.default_rng(SEED)
per_stratum = VALIDATION_N // len(strata)
val_pool = []
for v, cat, sub in strata:
    if len(sub) == 0: continue
    neg = sub[sub['negated_action']==True]
    non = sub[sub['negated_action']==False]
    tn = min(len(neg), per_stratum // 3)
    tnn = min(len(non), per_stratum - tn)
    picks = []
    if tn > 0: picks.append(neg.sample(tn, random_state=SEED))
    if tnn > 0: picks.append(non.sample(tnn, random_state=SEED))
    if picks: val_pool.append(pd.concat(picks))

val_df = pd.concat(val_pool).sample(frac=1, random_state=SEED).reset_index(drop=True) if val_pool else pd.DataFrame()
val_blind = val_df[['sent_id','sent','prev_sent','next_sent']].copy()
val_blind['연구자_코드'] = ''
val_blind['연구자_메모'] = ''
val_blind.to_csv(OUT/'validation_blind_v3.csv', index=False)

val_key = val_df[['sent_id','doc_id','version','type','date','category',
                   'rebel_both','rebel_inst_only','rebel_pers_only',
                   'ideology_axis','negated_action','has_ambiguous',
                   'action_hits','inst_hits','pers_hits','ideo_term_hits']].copy()
val_key.to_csv(OUT/'validation_key_do_not_share_v3.csv', index=False)
print(f"\n검증 블라인드 샘플: {len(val_blind)}건 → validation_blind_v3.csv")

import shutil
shutil.copy(Path(__file__).parent/'config_v3.yaml', OUT/'config_v3.yaml')
shutil.copy(Path(__file__).parent/'vocab_v3.py', OUT/'vocab_v3.py')

print("\n" + "="*78)
print(" v3.0 사전 등록 + 분류 완료.")
print(" 다음 단계: 연구자가 validation_blind_v3.csv의 샘플을 수동 코딩.")
print(" 저항_이념적_대상, 저항_개인적_대상, 선택_주체성, 병리, 혼합, 기타 중 하나.")
print("="*78)
