"""
2013 채식주의자 vs 2021 채식자 — 두 명명 축으로 재구성
A축 (이념적 명명): 교리·입장 + 저항·투쟁
B축 (실천적 명명): 비움·금욕 + 몸·신체 + 식물화
제외: 병리·광기·꿈, 각성·내면, 선택·행위
"""
import pandas as pd
import re
from pathlib import Path
from scipy.stats import fisher_exact, mannwhitneyu

OUT = Path("/home/user/-/data/title_analysis")
corpus = pd.read_pickle(OUT / 'corpus.pkl')
corpus['date'] = pd.to_datetime(corpus['date'], errors='coerce')

NOBEL_CUT = pd.Timestamp('2024-10-10')
PAIR_B_START = pd.Timestamp('2021-01-01')

TITLE_STRS = ['《素食主义者》','《素食者》','《素食》','"素食主义者"','"素食者"',
              "'素食主义者'","'素食者'",'素食主义者','素食者']
def strip_titles(t):
    for s in TITLE_STRS: t = t.replace(s, '  ')
    return t
corpus['content_s'] = corpus['content'].fillna('').apply(strip_titles)

# ==== 축 A: 이념적 명명 ====
A_WORDS = {
    # 교리·입장
    '信念': '신념', '理念': '이념', '立场': '입장', '思想': '사상',
    '意识形态': '이데올로기', '观念': '관념', '价值观': '가치관',
    # '主义'는 제목 제거 후 복합어 분리 필요 → 별도 처리
    # 저항·투쟁
    '反抗': '반항', '抵抗': '저항', '抗争': '항쟁', '反叛': '반역',
    '斗争': '투쟁', '抗议': '항의', '革命': '혁명',
}

# 主义(복합어 분리: 女性主义·共产主义 등 제거 후 단독 主义)
COMPOUND_主义 = ['女性主义','女权主义','男性主义','男权主义','素食主义',
                 '国家主义','社会主义','资本主义','共产主义','马克思主义',
                 '人道主义','自由主义','民族主义','个人主义','利己主义',
                 '利他主义','完美主义','现实主义','理想主义','浪漫主义',
                 '形式主义','机会主义','乐观主义','悲观主义','虚无主义']

# ==== 축 B: 실천적 명명 ====
B_WORDS = {
    # 비움·금욕
    '纯粹': '순수', '空': '공·비어있음', '净': '정결', '禁欲': '금욕',
    '吃素': '채식하다', '素颜': '민낯',
    # 몸·신체
    '身体': '몸·신체', '肉身': '육신', '肉体': '육체',
    '皮肤': '피부', '骨头': '뼈', '血': '피',
    # 식물화
    '植物': '식물', '树': '나무', '花': '꽃', '绿': '초록',
    '叶子': '잎', '阳光': '햇빛', '光合': '광합성',
}

YEONGHYE_REFS = ['英惠', '英慧', '女主', '主人公', '妹妹']
WINDOW = 20

def extract_yh_context(text, refs=YEONGHYE_REFS, window=WINDOW):
    spans = []
    for ref in refs:
        for m in re.finditer(re.escape(ref), text):
            spans.append((max(0, m.start()-window), min(len(text), m.end()+window)))
    if not spans: return ''
    spans.sort()
    merged = [spans[0]]
    for s, e in spans[1:]:
        ls, le = merged[-1]
        if s <= le: merged[-1] = (ls, max(le, e))
        else: merged.append((s, e))
    return ' '.join(text[s:e] for s, e in merged)

def count_A(context):
    """A축 어휘 출현 수"""
    n = 0
    for w in A_WORDS: n += context.count(w)
    # 主义 단독: 복합어 먼저 제거
    temp = context
    for c in COMPOUND_主义: temp = temp.replace(c, '  ')
    n += temp.count('主义')
    return n

def count_B(context):
    """B축 어휘 출현 수"""
    return sum(context.count(w) for w in B_WORDS)

corpus['yh_context'] = corpus['content_s'].apply(extract_yh_context)
corpus['n_A'] = corpus['yh_context'].apply(count_A)
corpus['n_B'] = corpus['yh_context'].apply(count_B)
corpus['has_yh'] = corpus['yh_context'].str.len() > 0

def analyze(subset_label, df_subset):
    print(f"\n{'='*78}")
    print(f" {subset_label}")
    print(f"{'='*78}")
    for t in ['단평', '장평']:
        print(f"\n  ── {t} ──")
        for v in ['2013', '2021']:
            sub = df_subset[(df_subset['type']==t) & (df_subset['version']==v)]
            N = len(sub)
            Nyh = sub['has_yh'].sum()
            sub_cooccur = sub[(sub['n_A']>0) | (sub['n_B']>0)]
            Ncoo = len(sub_cooccur)
            totA = int(sub['n_A'].sum())
            totB = int(sub['n_B'].sum())
            if Ncoo == 0:
                print(f"    {v} N={N} (영혜 지칭 {Nyh}, 공출현 0)")
                continue
            # 리뷰 단위 분류
            A_dom = ((sub['n_A'] > sub['n_B']) & (sub['n_A'] > 0)).sum()
            B_dom = ((sub['n_B'] > sub['n_A']) & (sub['n_B'] > 0)).sum()
            mix = ((sub['n_A'] > 0) & (sub['n_A'] == sub['n_B'])).sum()
            print(f"    {v}  N={N}  영혜지칭={Nyh}  공출현={Ncoo}")
            print(f"      어휘 총: A(이념)={totA}  B(실천)={totB}")
            print(f"      리뷰 분류 (공출현 중): A우세 {A_dom}({A_dom/Ncoo*100:.1f}%)  "
                  f"B우세 {B_dom}({B_dom/Ncoo*100:.1f}%)  혼합 {mix}({mix/Ncoo*100:.1f}%)")

# Pre-Nobel 전체
pre = corpus[corpus['nobel_phase']=='pre'].copy()
analyze("[결과 1] Pre-Nobel 전체 (2024-10-10 이전 모든 리뷰)", pre)

# 공존 기간 (쌍 B: 2021-01-01~Nobel 이전)
mask_B = (corpus['date'] >= PAIR_B_START) & (corpus['date'] < NOBEL_CUT) & corpus['date'].notna()
coexist = corpus[mask_B].copy()
analyze("[결과 2] 쌍 B 공존 기간 (2021-01-01~Nobel 이전)", coexist)

# 전체 (Nobel 포함, 참고)
analyze("[결과 3] 전체 코퍼스 (Nobel 전후 모두 포함, 참고)", corpus)

# A·B 하위 결 세부
print("\n" + "="*78)
print(" [세부] 2013 vs 2021 하위 결별 총 어휘 출현 (Pre-Nobel 전체, 장평)")
print("="*78)
for sub_name, words in [
    ('A·교리입장', ['信念','理念','立场','思想','意识形态','观念','价值观']),
    ('A·저항투쟁', ['反抗','抵抗','抗争','反叛','斗争','抗议','革命']),
    ('A·主义단독', '__main__'),
    ('B·비움금욕', ['纯粹','空','净','禁欲','吃素','素颜']),
    ('B·몸신체',   ['身体','肉身','肉体','皮肤','骨头','血']),
    ('B·식물화',   ['植物','树','花','绿','叶子','阳光','光合']),
]:
    row = {'label': sub_name}
    for v in ['2013','2021']:
        sub = pre[(pre['type']=='장평') & (pre['version']==v)]
        total = 0
        if words == '__main__':
            for _, r in sub.iterrows():
                temp = r['yh_context']
                for c in COMPOUND_主义: temp = temp.replace(c, '  ')
                total += temp.count('主义')
        else:
            for w in words:
                total += int(sub['yh_context'].str.count(w).sum())
        row[v] = total
    print(f"  {row['label']:14s}  2013={row['2013']:5d}  2021={row['2021']:5d}  (장평 N: 39 vs 628)")

corpus.to_pickle(OUT/'corpus_two_names.pkl')
print(f"\n저장: {OUT/'corpus_two_names.pkl'}")
