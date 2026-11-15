"""
장평(long reviews) 3개 파일 1차 진단
"""
import pandas as pd
from pathlib import Path

UPLOAD_DIR = Path("/root/.claude/uploads/b7778a8c-4fe2-5365-bdb4-309a2df25733")

files = {
    "2013": UPLOAD_DIR / "e63edcdf-douban_review_______2013.xlsx",
    "2016": UPLOAD_DIR / "82226fc2-douban_review_____2016.xlsx",
    "2021": UPLOAD_DIR / "786b1cdd-douban_review_____2021.xlsx",
}

for version, path in files.items():
    print(f"\n{'='*70}")
    print(f"📄 {version}본 : {path.name}")
    print(f"파일 크기: {path.stat().st_size / 1024 / 1024:.2f} MB")
    print("="*70)

    # 모든 시트 확인
    xl = pd.ExcelFile(path)
    print(f"시트 수: {len(xl.sheet_names)}개")
    print(f"시트명: {xl.sheet_names}")

    for sheet in xl.sheet_names:
        df = pd.read_excel(path, sheet_name=sheet)
        print(f"\n  📋 시트 '{sheet}'")
        print(f"     행 수: {len(df)}")
        print(f"     컬럼 수: {len(df.columns)}")
        print(f"     컬럼명: {list(df.columns)}")
        print(f"     데이터 타입:")
        for col, dtype in df.dtypes.items():
            print(f"       - {col}: {dtype}")
        print(f"     결측치:")
        null_counts = df.isnull().sum()
        for col, n in null_counts.items():
            if n > 0:
                print(f"       - {col}: {n}건")
        if null_counts.sum() == 0:
            print(f"       (결측치 없음)")

        # 첫 2행 샘플
        print(f"\n     첫 2행 샘플:")
        for i, row in df.head(2).iterrows():
            print(f"     [행 {i}]")
            for col in df.columns:
                val = str(row[col])[:80]
                print(f"       {col}: {val}")
