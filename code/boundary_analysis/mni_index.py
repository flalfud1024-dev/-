"""
월경·내재 지수(Mi-Nae Index, MNI) 계산 + 통계 검증 + 대표 리뷰 발췌
"""
import pandas as pd
from pathlib import Path
from collections import Counter
from scipy import stats
import jieba3

_j = jieba3.jieba3()

UPLOAD_DIR = Path("/root/.claude/uploads/b7778a8c-4fe2-5365-bdb4-309a2df25733")

comment_files = {
    "2013": UPLOAD_DIR / "80598f8a-douban_comment_______2013.xlsx",
    "2016": UPLOAD_DIR / "f9de7f5d-douban_comment_____2016.xlsx",
    "2021": UPLOAD_DIR / "65984d92-douban_comment_____2021.xlsx",
}

CHAR_ALIASES = {
    '영혜': ['英惠', '英慧', '英恵', '妹妹', '女主'],
    '형부': ['姐夫', '姊夫'],
    '인혜': ['仁惠', '仁慧', '姐姐'],
}

# 월경 vs 내재 어휘 세트 (확장)
WOLGYEONG = {
    '跨越', '突破', '冲破', '摆脱', '逃离', '逃脱', '越过', '走出', '离开',
    '翻越', '超越', '脱离', '飞跃', '抛弃', '抛下', '放手', '放下',
    '跨过', '放弃', '遗弃', '弃', '走向', '走了', '去了', '离去',
    '冲出', '走掉', '远离', '抽离', '彻底', '脱身', '摆脱',
    '飞翔', '飞走', '出走', '飞', '翅膀', '天空'
}

NAEJAE = {
    '留下', '承担', '忍受', '守住', '照顾', '继续', '维持', '保持', '坚持',
    '承受', '扛起', '留', '守', '抚养', '支撑', '处理', '收拾', '负担',
    '陪伴', '留在', '待在', '困住', '束缚', '捆绑',
    '困', '守护', '保护', '抚育', '养育', '留住', '担起',
    '代替', '替代', '代为'
}

STOPWORDS = {'的', '了', '是', '在', '和', '有', '也', '就', '不', '都', '要', '与', '把',
             '被', '让', '对', '从', '到', '向', '比', '给', '过', '为', '所', '用'}

def extract_char_contexts(text, aliases, window=40):
    contexts = []
    for alias in aliases:
        idx = 0
        while True:
            pos = text.find(alias, idx)
            if pos == -1:
                break
            start = max(0, pos - window)
            end = min(len(text), pos + len(alias) + window)
            contexts.append(text[start:end])
            idx = pos + len(alias)
    return contexts

def tokenize(text):
    return _j.cut_text(text)

def count_wolgyeong_naejae(texts, aliases):
    """특정 인물 주변의 월경/내재 어휘 출현 횟수"""
    w_count = 0
    n_count = 0
    n_contexts = 0
    for t in texts:
        contexts = extract_char_contexts(t, aliases)
        for ctx in contexts:
            n_contexts += 1
            tokens = tokenize(ctx)
            for tk in tokens:
                if tk in WOLGYEONG:
                    w_count += 1
                elif tk in NAEJAE:
                    n_count += 1
    return w_count, n_count, n_contexts

# ─── 데이터 로드 ───
data = {}
for v, p in comment_files.items():
    df = pd.read_excel(p, sheet_name=0)
    data[v] = df['content'].fillna('').astype(str).tolist()

# ─── MNI 매트릭스 계산 ───
print("="*78)
print(" 월경·내재 지수 (Mi-Nae Index, MNI) 매트릭스")
print(" MNI = (월경 어휘 출현 수) / (내재 어휘 출현 수)")
print(" MNI > 1.0 = 월경자 (경계 넘는 자)")
print(" MNI = 1.0 = 경계인 (균형)")
print(" MNI < 1.0 = 내재자 (경계 안에 머무는 자)")
print("="*78)

mni_matrix = {}
raw_counts = {}

for char_name, aliases in CHAR_ALIASES.items():
    mni_matrix[char_name] = {}
    raw_counts[char_name] = {}
    for v in ['2013', '2016', '2021']:
        w, n, nc = count_wolgyeong_naejae(data[v], aliases)
        mni = w / n if n > 0 else float('inf')
        mni_matrix[char_name][v] = mni
        raw_counts[char_name][v] = (w, n, nc)

# ─── 표 출력 ───
print(f"\n{'─'*78}")
print(f"  【MNI 매트릭스】")
print(f"{'─'*78}")
print(f"  {'인물':<8} {'TT1 (2013)':^15} {'TT2 (2016)':^15} {'TT3 (2021)':^15}")
print(f"  {'-'*8} {'-'*15} {'-'*15} {'-'*15}")
for char in ['영혜', '형부', '인혜']:
    row = f"  {char:<8}"
    for v in ['2013', '2016', '2021']:
        mni = mni_matrix[char][v]
        marker = "↑월경" if mni > 1.2 else ("↓내재" if mni < 0.8 else "≈균형")
        row += f"  {mni:>5.2f} ({marker})"
    print(row)

print(f"\n{'─'*78}")
print(f"  【원시 수치】 (월경 / 내재 / 전체 맥락)")
print(f"{'─'*78}")
print(f"  {'인물':<8} {'TT1 (2013)':^20} {'TT2 (2016)':^20} {'TT3 (2021)':^20}")
print(f"  {'-'*8} {'-'*20} {'-'*20} {'-'*20}")
for char in ['영혜', '형부', '인혜']:
    row = f"  {char:<8}"
    for v in ['2013', '2016', '2021']:
        w, n, nc = raw_counts[char][v]
        row += f"  {w:>3}월경/{n:>3}내재 ({nc:>3}건)"
    print(row)

# ─── ASCII 시각화 ───
print(f"\n{'─'*78}")
print(f"  【시각화: MNI = 1.0 기준】")
print(f"{'─'*78}")
print(f"           0.0   0.5   1.0   1.5   2.0   2.5   3.0")
print(f"           |-----|-----|-----|-----|-----|-----|")
print(f"                          [균형]")
for char in ['영혜', '형부', '인혜']:
    for v in ['2013', '2016', '2021']:
        mni = mni_matrix[char][v]
        # 0-3 범위를 42칸으로
        pos = int(min(mni, 3.0) / 3.0 * 42)
        bar = ' ' * pos + '●'
        marker = "⭐ 월경자" if mni > 1.2 else ("🔒 내재자" if mni < 0.8 else "⚖  경계인")
        print(f"  {char}/{v} |{bar:<44}| MNI={mni:.2f} {marker}")

# ─── 통계 검증 ───
print(f"\n{'─'*78}")
print(f"  【통계 검증】 χ² 독립성 검정: 판본 × 월경/내재 분포")
print(f"{'─'*78}")
for char in ['영혜', '형부', '인혜']:
    # 3x2 분할표
    obs = []
    for v in ['2013', '2016', '2021']:
        w, n, _ = raw_counts[char][v]
        obs.append([w, n])

    try:
        chi2, p, dof, expected = stats.chi2_contingency(obs)
        sig = "⭐ 유의미" if p < 0.05 else "— 유의미하지 않음"
        print(f"  {char:<6} χ²={chi2:.3f}, dof={dof}, p={p:.4f}  {sig}")
    except Exception as e:
        print(f"  {char:<6} 계산 불가 ({e})")

# ─── 대표 리뷰 발췌 ───
print(f"\n{'='*78}")
print(f" 【대표 리뷰 발췌】 각 인물의 월경/내재 어휘 포함 리뷰 샘플")
print(f"{'='*78}")

for char_name, aliases in CHAR_ALIASES.items():
    for category, word_set, label in [(WOLGYEONG, WOLGYEONG, "월경"), (NAEJAE, NAEJAE, "내재")]:
        samples_by_version = {'2013': [], '2016': [], '2021': []}
        for v in ['2013', '2016', '2021']:
            for t in data[v]:
                ctxs = extract_char_contexts(t, aliases)
                for ctx in ctxs:
                    tokens = tokenize(ctx)
                    hits = [tk for tk in tokens if tk in word_set]
                    if hits:
                        samples_by_version[v].append((ctx.replace('\n', ' '), hits))

        print(f"\n▸ {char_name} + [{label}] 어휘 포함 리뷰:")
        for v in ['2013', '2016', '2021']:
            samps = samples_by_version[v]
            if samps:
                print(f"  [{v}본] ({len(samps)}건 중 2개)")
                for ctx, hits in samps[:2]:
                    hit_str = ', '.join(set(hits))
                    print(f"    ◦ [{hit_str}] ...{ctx[:120]}...")
