"""
독자반응 선 분석 → 인물 묘사 지도 추출
세 판본 단평·장평에서 영혜·형부·인혜 묘사 어휘 추출 및 사후 분류
"""
import pandas as pd
import re
from pathlib import Path
from collections import Counter
import jieba3
_j = jieba3.jieba3()

UPLOAD_DIR = Path("/root/.claude/uploads/b7778a8c-4fe2-5365-bdb4-309a2df25733")

comment_files = {
    "2013": UPLOAD_DIR / "80598f8a-douban_comment_______2013.xlsx",
    "2016": UPLOAD_DIR / "f9de7f5d-douban_comment_____2016.xlsx",
    "2021": UPLOAD_DIR / "65984d92-douban_comment_____2021.xlsx",
}
review_files = {
    "2013": UPLOAD_DIR / "e63edcdf-douban_review_______2013.xlsx",
    "2016": UPLOAD_DIR / "82226fc2-douban_review_____2016.xlsx",
    "2021": UPLOAD_DIR / "786b1cdd-douban_review_____2021.xlsx",
}

# 인물 호칭
CHAR_ALIASES = {
    '영혜': ['英惠', '英慧', '英恵', '妹妹', '女主'],
    '형부': ['姐夫', '姊夫'],
    '인혜': ['仁惠', '仁慧', '姐姐'],
}

# 중국어 불용어 (최소한)
STOPWORDS = set('的了是在我都和就有也不这那你他她它们么就与及已而或但虽因为所以如果虽然只要以及之于'
                '这个那个一个一样一些什么怎么为什么因此然后还有非常真的其实其中可以可能会不会不是'
                '觉得感觉自己他们她们一下一直已经应该或许就是就要来说用来好像以上以下以外之外之内'
                '里面外面上面下面前面后面之前之后现在以后已经了的吗啊呢哦呀也么过着上下中出入去来'.split())

STOPWORDS |= set('，。！？、；：""''【】《》（）()[]{}─——…—.-'.split())
STOPWORDS |= {'的', '了', '是', '在', '和', '有', '也', '就', '不', '都', '要', '与', '把',
              '被', '让', '对', '从', '到', '向', '比', '给', '过', '为', '所', '用'}

# 사후 분류 범주 (귀납적으로 테마 할당)
CATEGORIES = {
    '월경(경계 넘기)': {
        '跨越', '突破', '冲破', '摆脱', '逃离', '逃脱', '越过', '走出', '离开',
        '翻越', '超越', '脱离', '飞跃', '抽离', '抛弃', '抛下', '放手', '放下',
        '跨过', '放弃', '遗弃', '弃', '走向', '走了', '去了', '离去'
    },
    '내재(머묾·지킴)': {
        '留下', '承担', '忍受', '守住', '照顾', '继续', '维持', '保持', '坚持',
        '承受', '扛起', '留', '守', '抚养', '支撑', '处理', '收拾', '负担',
        '陪伴', '留在', '待在', '禁锢', '困在', '困住', '束缚', '捆绑'
    },
    '정신·광기': {
        '疯', '疯了', '发疯', '疯狂', '精神病', '精神', '异常', '变异', '幻想',
        '幻觉', '梦境', '梦', '病', '病态', '失常', '错乱', '扭曲', '癫狂',
        '歇斯底里', '崩溃', '破碎'
    },
    '저항·거부': {
        '反抗', '抵抗', '拒绝', '挑战', '反叛', '抗拒', '反对', '不吃', '不要',
        '沉默', '不说', '不吃肉', '拒食', '绝食', '抗议'
    },
    '폭력·억압': {
        '暴力', '强迫', '殴打', '侵犯', '压迫', '压抑', '欺负', '虐待', '伤害',
        '控制', '支配', '施暴', '强奸', '强暴', '摧残', '欺凌', '扼杀'
    },
    '신체·식물': {
        '身体', '肉体', '树', '植物', '花', '叶子', '光合作用', '血', '血液',
        '肌肤', '乳房', '胎记', '蒙古斑', '裸体'
    },
    '자유·해방': {
        '自由', '解放', '飞', '翅膀', '天空', '飞翔', '飞走', '自我', '觉醒'
    },
    '고독·주변': {
        '孤独', '孤立', '边缘', '边缘化', '疏离', '隔绝', '隔离', '孤单',
        '一个人', '独自', '异化'
    },
    '피해·희생': {
        '牺牲', '受害', '受害者', '可怜', '可悲', '无奈', '无助', '被害', '痛苦',
        '悲惨', '凄惨', '悲剧'
    },
    '가족·관계': {
        '家庭', '父亲', '母亲', '丈夫', '孩子', '家人', '婚姻', '家族', '亲人',
        '爸爸', '妈妈'
    },
    '사회·제도': {
        '社会', '规范', '制度', '父权', '男权', '女权', '男性', '女性', '男人',
        '女人', '性别', '阶层', '家庭主妇', '父权制', '男权社会'
    },
    '예술·창작': {
        '艺术', '创作', '作品', '画', '美', '美学', '艺术家', '创造'
    },
    '죽음': {
        '死', '死亡', '死去', '自杀', '离世', '走了', '去了', '终结', '结束'
    },
}

# 어휘를 범주에 매핑하는 역사전
WORD_TO_CAT = {}
for cat, words in CATEGORIES.items():
    for w in words:
        WORD_TO_CAT[w] = cat

def extract_char_contexts(text, aliases, window=40):
    """인물 호칭 주변 ±window 글자 추출"""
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
    """jieba3로 분절"""
    words = _j.cut_text(text)
    return [w for w in words if w not in STOPWORDS and len(w) >= 2 and not w.isdigit()]

def analyze_character(texts, char_name, aliases):
    """특정 인물 주변 공출현 어휘 분석"""
    all_tokens = []
    n_contexts = 0
    for t in texts:
        contexts = extract_char_contexts(t, aliases)
        for ctx in contexts:
            n_contexts += 1
            tokens = tokenize(ctx)
            # 자기 자신(호칭)은 제외
            tokens = [tk for tk in tokens if tk not in aliases]
            all_tokens.extend(tokens)
    return Counter(all_tokens), n_contexts

def categorize_counter(counter):
    """공출현 어휘를 범주별로 집계"""
    cat_counts = Counter()
    for word, n in counter.items():
        if word in WORD_TO_CAT:
            cat_counts[WORD_TO_CAT[word]] += n
    return cat_counts


# ─── 실행 ───
print("="*80)
print(" 독자반응 선 분석 — 인물 묘사 지도 (단평 + 장평)")
print("="*80)

# 단평만 먼저 (판본별 분리 가능)
print(f"\n{'='*80}")
print(f" 【PART 1】 단평 데이터 (판본별 분리)")
print(f"{'='*80}")

for data_type, files in [("단평", comment_files)]:
    for v, p in files.items():
        df = pd.read_excel(p, sheet_name=0)
        texts = df['content'].fillna('').astype(str).tolist()
        print(f"\n{'─'*80}")
        print(f"◆ {v}본 {data_type} ({len(texts)}건)")
        print(f"{'─'*80}")

        for char_name, aliases in CHAR_ALIASES.items():
            counter, n_ctx = analyze_character(texts, char_name, aliases)
            if n_ctx == 0:
                continue

            cat_counts = categorize_counter(counter)
            total_cat = sum(cat_counts.values())

            print(f"\n  ▸ {char_name} 언급 맥락: {n_ctx}건")
            print(f"    공출현 어휘 Top 15 (불용어 제외):")
            for w, n in counter.most_common(15):
                cat = WORD_TO_CAT.get(w, '')
                marker = f" [{cat}]" if cat else ""
                print(f"       {w:<10} {n:>3}회{marker}")

            if total_cat > 0:
                print(f"    범주별 비율 (분류된 어휘만 집계):")
                for cat, n in cat_counts.most_common():
                    pct = n / total_cat * 100
                    print(f"       {cat:<20}  {n:>3}회  ({pct:5.1f}%)")

# 장평은 publisher로 2021본만 필터링 (가장 데이터 많음)
print(f"\n\n{'='*80}")
print(f" 【PART 2】 장평 데이터 (publisher별 분리)")
print(f"{'='*80}")

df_long = pd.read_excel(review_files['2021'], sheet_name=0)
# publisher 라벨링된 것만 사용
publisher_groups = {
    '2013 (重庆/2013)': df_long['publisher'].astype(str).str.contains('2013|重庆', na=False),
    '2016 (漫遊/Taiwan)': df_long['publisher'].astype(str).str.contains('2016|漫遊', na=False),
    '2021 (四川/后浪)': df_long['publisher'].astype(str).str.contains('2021|四川', na=False),
}

for label, mask in publisher_groups.items():
    sub = df_long[mask]
    texts = sub['content'].fillna('').astype(str).tolist()
    print(f"\n{'─'*80}")
    print(f"◆ 장평 publisher 필터: {label} ({len(texts)}건)")
    print(f"{'─'*80}")

    for char_name, aliases in CHAR_ALIASES.items():
        counter, n_ctx = analyze_character(texts, char_name, aliases)
        if n_ctx == 0:
            continue

        cat_counts = categorize_counter(counter)
        total_cat = sum(cat_counts.values())

        print(f"\n  ▸ {char_name} 언급 맥락: {n_ctx}건")
        print(f"    공출현 어휘 Top 10 (불용어 제외):")
        for w, n in counter.most_common(10):
            cat = WORD_TO_CAT.get(w, '')
            marker = f" [{cat}]" if cat else ""
            print(f"       {w:<10} {n:>4}회{marker}")

        if total_cat > 0:
            print(f"    범주별 비율 (분류된 어휘만):")
            for cat, n in cat_counts.most_common():
                pct = n / total_cat * 100
                print(f"       {cat:<20}  {n:>4}회  ({pct:5.1f}%)")
