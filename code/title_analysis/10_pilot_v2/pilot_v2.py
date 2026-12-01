"""
파일럿 v2.0: 영혜 문장 분류 (저항, 주체화, 병리, 혼합, 기타)
설계: 사용자 2026-12-02 프로토콜

실행 순서:
1. 코퍼스 로드 및 정제 (단평, 장평 분리, Nobel 이전, 2013/2021만)
2. 문장 분할 (영혜 지칭어가 들어 있는 문장 추출)
3. 妹妹, 女主 KWIC 20개씩 뽑아 지칭 품질 점검 (리뷰어가 수동 확인 필요시)
4. jieba3 토큰화
5. 분류 규칙 적용 (저항/주체화/병리/혼합/기타 + 부정/모호/확신 표시)
6. 산출: classified_full.csv, validation_blind.csv (200문장), mixed_for_coding.csv

주의: 5단계 검증 통과 전에는 비교 분석(6단계 이후) 결과를 보고하지 않음.
"""
import pandas as pd
import numpy as np
import re
import sys
from pathlib import Path
import jieba3

sys.path.insert(0, str(Path(__file__).parent))
from vocab_v2 import (
    ACTION, OPPONENT, SELF, PATHOLOGY, NEGATION, AMBIGUOUS,
    YEONGHYE_REFS_INITIAL, OTHER_VERSION_MARKERS,
    TITLE_STRS, COMPOUND_主义,
)

# ─── Config ───
SEED = 42
NOBEL = pd.Timestamp('2024-10-10')
PERIOD_A = (pd.Timestamp('2021-01-01'), pd.Timestamp('2024-10-09'))
PERIOD_B_2013 = (pd.Timestamp('2013-10-01'), pd.Timestamp('2017-06-30'))
SENT_SPLIT = re.compile(r'[。！？；…\n]+')
NEG_SCOPE = 3
VALIDATION_N = 200
np.random.seed(SEED)

OUT = Path("/home/user/-/data/title_analysis/pilot_v2")
OUT.mkdir(parents=True, exist_ok=True)

corpus = pd.read_pickle("/home/user/-/data/title_analysis/corpus.pkl")
corpus['date'] = pd.to_datetime(corpus['date'], errors='coerce')
corpus['content'] = corpus['content'].fillna('').astype(str)

# 2013, 2021만 + Nobel 이전 + 날짜 유효
clean = corpus[corpus['version'].isin(['2013','2021'])].copy()
clean = clean[clean['date'].notna() & (clean['date'] < NOBEL)]
clean = clean.drop_duplicates(subset=['doc_id'])
clean = clean.drop_duplicates(subset=['username','content'])

# 최소 길이
clean['content_len'] = clean['content'].str.len()
clean = clean[((clean['type']=='장평') & (clean['content_len']>=200)) | (clean['type']=='단평')]

# 판본 혼동 식별 (주 분석에서 제외, 강건성 점검에서 포함)
def detect_confusion(row):
    text = row['content']
    v = row['version']
    confusions = []
    for mk in OTHER_VERSION_MARKERS.values():
        for kw in mk:
            if kw in text:
                if v=='2013' and kw in OTHER_VERSION_MARKERS['2013_mentions']: continue
                if v=='2021' and kw in OTHER_VERSION_MARKERS['2021_mentions']: continue
                confusions.append(kw)
    return confusions
clean['confusion_markers'] = clean.apply(detect_confusion, axis=1)
clean['has_confusion'] = clean['confusion_markers'].apply(len) > 0
main = clean[~clean['has_confusion']].copy()

# 제목 문자열 제거
def strip_titles(t):
    for s in TITLE_STRS: t = t.replace(s, '  ')
    return t
main['content_s'] = main['content'].apply(strip_titles)

print("="*78)
print(" 표 1: 정제 결과 N")
print("="*78)
tab1 = main.groupby(['version','type']).agg(
    N=('doc_id','count'),
    min_date=('date','min'),
    max_date=('date','max'),
    median_len=('content_len','median'),
).reset_index()
print(tab1.to_string(index=False))
tab1.to_csv(OUT/'tab1_N_after_cleaning.csv', index=False)

# ─── 영혜 지칭어 KWIC 점검 ───
print("\n" + "="*78)
print(" 표 2: 妹妹, 女主 KWIC 20개 점검 (지칭 품질)")
print("="*78)

def kwic(text, token, win=30):
    hits = []
    for m in re.finditer(re.escape(token), text):
        s = max(0, m.start()-win)
        e = min(len(text), m.end()+win)
        hits.append(text[s:e])
    return hits

rng = np.random.default_rng(SEED)
for check_ref in ['妹妹', '女主']:
    mask = main['content_s'].str.contains(check_ref, na=False)
    sub = main[mask].copy()
    if len(sub) >= 20:
        sample_idx = rng.choice(len(sub), 20, replace=False)
        samples = sub.iloc[sample_idx]
    else:
        samples = sub
    rows = []
    for _, r in samples.iterrows():
        for ctx in kwic(r['content_s'], check_ref)[:1]:
            rows.append({
                'ref': check_ref,
                'version': r['version'],
                'type': r['type'],
                'doc_id': r['doc_id'],
                'context': ctx,
            })
    kdf = pd.DataFrame(rows)
    kdf.to_csv(OUT/f'tab2_kwic_{check_ref}.csv', index=False)
    print(f"\n[{check_ref}] 20개 샘플 → tab2_kwic_{check_ref}.csv")
    for r in rows[:5]:
        print(f"  [{r['version']}/{r['type']}] ...{r['context']}...")

# 사용자 수동 점검 지시
print("\n수동 점검: 각 KWIC CSV를 열어 영혜 지칭이 아닌 비율이 20% 초과시 해당 지칭어 제외하고 재실행.")
print("v2.0 파일럿은 YEONGHYE_REFS_INITIAL 그대로 사용.")

YH_REFS = set(YEONGHYE_REFS_INITIAL)

# ─── 문장 분할 및 영혜 문장 추출 ───
print("\n" + "="*78)
print(" 영혜 문장 추출 중...")
print("="*78)

def split_sentences(text):
    sents = SENT_SPLIT.split(text)
    return [s.strip() for s in sents if s.strip()]

def has_yh(sent):
    return any(ref in sent for ref in YH_REFS)

# jieba3 토크나이저
tokenizer = jieba3.jieba3()

records = []
for _, row in main.iterrows():
    content_s = row['content_s']
    sents = split_sentences(content_s)
    for idx, sent in enumerate(sents):
        if not has_yh(sent):
            continue
        prev_sent = sents[idx-1] if idx > 0 else ''
        next_sent = sents[idx+1] if idx < len(sents)-1 else ''
        records.append({
            'doc_id': row['doc_id'],
            'version': row['version'],
            'type': row['type'],
            'date': row['date'],
            'useful': row['useful'],
            'rating': row['rating'],
            'sent_idx': idx,
            'sent': sent,
            'prev_sent': prev_sent,
            'next_sent': next_sent,
        })
sent_df = pd.DataFrame(records)
sent_df['sent_id'] = ['s_' + str(i).zfill(6) for i in range(len(sent_df))]
print(f"영혜 지칭 포함 문장: {len(sent_df)}건")
print(sent_df.groupby(['version','type']).size().unstack(fill_value=0))

# ─── 토큰화 및 분류 ───
def classify_sent(sent):
    """토큰 일치로 어휘 검출 후 분류"""
    tokens = tokenizer.cut_text(sent)
    tokset = tokens  # list, duplicates 유지
    # 복합어 主义 처리: 토큰이 복합어면 그 토큰은 '主义' 집계에서 제외
    # (jieba3가 女性主义를 하나의 토큰으로 반환하는지 여부와 무관하게,
    #  토큰 일치이므로 '主义' 단독 토큰만 걸림)
    action_hits = [t for t in tokset if t in ACTION]
    opp_hits = [t for t in tokset if t in OPPONENT]
    self_hits = [t for t in tokset if t in SELF]
    path_hits = [t for t in tokset if t in PATHOLOGY]
    # 부정 표지: 행위 어휘 앞 3토큰 안
    negated_action = False
    if action_hits:
        for i, tok in enumerate(tokens):
            if tok in ACTION:
                start = max(0, i-NEG_SCOPE)
                if any(tokens[j] in NEGATION for j in range(start, i)):
                    negated_action = True
                    break
    # 분류 규칙
    has_action = len(action_hits) > 0
    has_opp = len(opp_hits) > 0
    has_path = len(path_hits) > 0
    has_self = len(self_hits) > 0
    if has_path and has_action:
        category = '혼합'
    elif has_path and not has_action:
        category = '병리'
    elif has_action and has_opp:
        category = '저항'
    elif has_action and not has_opp:
        category = '주체화'
    else:
        category = '기타'
    confidence_high_subj = (category == '주체화') and has_self
    has_ambiguous = any(t in AMBIGUOUS for t in tokset)
    return {
        'tokens': '|'.join(tokens),
        'action_hits': ','.join(action_hits),
        'opp_hits': ','.join(opp_hits),
        'self_hits': ','.join(self_hits),
        'path_hits': ','.join(path_hits),
        'category': category,
        'negated_action': negated_action,
        'confidence_high_subj': confidence_high_subj,
        'has_ambiguous': has_ambiguous,
    }

print("\n분류 중...")
cls_rows = sent_df['sent'].apply(classify_sent)
cls_df = pd.DataFrame(cls_rows.tolist())
full = pd.concat([sent_df.reset_index(drop=True), cls_df.reset_index(drop=True)], axis=1)
full.to_csv(OUT/'classified_full.csv', index=False)
print(f"분류 완료: {len(full)}건 → classified_full.csv")

print("\n[분류 분포, 참고 수치 — 검증 전 비교 분석 보고 금지]")
dist = full.groupby(['version','type','category']).size().unstack(fill_value=0)
print(dist)

# ─── 혼합 문장 질적 코딩용 ───
mixed = full[full['category']=='혼합'].copy()
mixed[['sent_id','doc_id','version','type','date','sent','prev_sent','next_sent',
       'action_hits','opp_hits','path_hits','negated_action']].to_csv(
    OUT/'mixed_for_coding.csv', index=False)
print(f"\n혼합 문장: {len(mixed)}건 → mixed_for_coding.csv")

# ─── 검증용 블라인드 CSV (200문장) ───
# 층화 추출: 판본 x 분류 (혼합, 기타 제외하고 저항/주체화/병리 중심)
# 단, 부정 표시 문장 우선 포함
print("\n검증용 블라인드 CSV 생성...")

cats_for_validation = ['저항', '주체화', '병리']
strata = []
for v in ['2013', '2021']:
    for cat in cats_for_validation:
        sub = full[(full['version']==v) & (full['category']==cat)]
        strata.append((v, cat, sub))

# 부정 표시 문장 우선 샘플링, 그 다음 나머지 균등
rng = np.random.default_rng(SEED)
target_per_stratum = VALIDATION_N // (len(strata))  # 6 strata → 각 33
val_pool = []
for v, cat, sub in strata:
    if len(sub) == 0:
        continue
    neg = sub[sub['negated_action']==True]
    nonneg = sub[sub['negated_action']==False]
    take_neg = min(len(neg), target_per_stratum // 3)
    take_nonneg = min(len(nonneg), target_per_stratum - take_neg)
    picks = []
    if take_neg > 0:
        picks.append(neg.sample(take_neg, random_state=SEED))
    if take_nonneg > 0:
        picks.append(nonneg.sample(take_nonneg, random_state=SEED))
    if picks:
        val_pool.append(pd.concat(picks))

val_df = pd.concat(val_pool) if val_pool else pd.DataFrame()
# 섞기
val_df = val_df.sample(frac=1, random_state=SEED).reset_index(drop=True)
# 블라인드 열 구성: 판본, 날짜, 기계 분류 결과를 가림
val_blind = val_df[['sent_id','sent','prev_sent','next_sent']].copy()
val_blind['연구자_코드'] = ''
val_blind['연구자_메모'] = ''
val_blind.to_csv(OUT/'validation_blind.csv', index=False)

# 매칭용 (연구자 코딩 결과가 돌아오면 join 할 키)
val_key = val_df[['sent_id','doc_id','version','type','date','category',
                   'negated_action','has_ambiguous','action_hits','opp_hits','path_hits']].copy()
val_key.to_csv(OUT/'validation_key_do_not_share.csv', index=False)

print(f"검증 블라인드 샘플: {len(val_blind)}건 → validation_blind.csv")
print(f"키 파일 (연구자에게 넘기지 않음): validation_key_do_not_share.csv")

# config, vocab 복사
import shutil
shutil.copy(Path(__file__).parent/'config_v2.yaml', OUT/'config_v2.yaml')
shutil.copy(Path(__file__).parent/'vocab_v2.py', OUT/'vocab_v2.py')

print("\n" + "="*78)
print(" 사전 등록 및 분류 완료.")
print(" 다음 단계: 연구자가 validation_blind.csv의 200문장을")
print("   판본, 날짜, 기계 분류 결과를 모르는 상태로 직접 코딩.")
print("   저항, 주체화, 병리, 혼합, 기타 중 하나 + 메모.")
print(" 검증 단계가 끝나기 전까지는 비교 분석 결과를 보고하지 않음.")
print("="*78)
