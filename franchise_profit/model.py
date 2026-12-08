"""حسابات التنبؤ بربح الفرع من عدد سكان المدينة."""
import io

import numpy as np
import pandas as pd

MIN_ROWS = 8


def read_file(raw: bytes, name: str) -> pd.DataFrame:
    """يقرأ Excel أو CSV أو TXT ويكتشف صف العناوين والفاصل تلقائياً."""
    if name.lower().endswith(".xlsx"):
        df = pd.read_excel(io.BytesIO(raw), header=None)
    else:
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = raw.decode("cp1256", errors="replace")
        first = next((ln for ln in text.splitlines() if ln.strip()), "")
        if not first:
            raise ValueError("الملف فارغ.")
        sep = next((s for s in (";", "\t", ",") if s in first), r"\s+")
        df = pd.read_csv(io.StringIO(text), sep=sep, header=None)
    df = df.dropna(how="all").dropna(axis=1, how="all").reset_index(drop=True)
    if df.empty or df.shape[1] < 2:
        raise ValueError("يجب أن يحتوي الملف على عمودين: عدد السكان والربح.")
    if pd.to_numeric(df.iloc[0], errors="coerce").isna().any():
        df.columns = [str(c).strip() for c in df.iloc[0]]
        df = df.iloc[1:].reset_index(drop=True)
    else:
        df.columns = [f"العمود {i + 1}" for i in range(df.shape[1])]
    if df.columns.duplicated().any():
        raise ValueError("توجد أعمدة بنفس الاسم في الملف.")
    return df


def guess_columns(columns):
    """يخمّن عمودي السكان والربح من أسمائهما، وإلا أول عمودين."""
    def find(words, default):
        return next((i for i, c in enumerate(columns) if any(w in str(c).lower() for w in words)), default)

    x = find(("pop", "سكان"), 0)
    y = find(("profit", "ربح", "أرباح", "ارباح"), 1)
    if x == y:
        y = 0 if x else 1
    return x, y


def clean(df, x_col, y_col) -> pd.DataFrame:
    data = pd.DataFrame({
        "x": pd.to_numeric(df[x_col], errors="coerce"),
        "y": pd.to_numeric(df[y_col], errors="coerce"),
    }).replace([np.inf, -np.inf], np.nan).dropna()
    data = data[data["x"] >= 0].reset_index(drop=True)
    if len(data) < MIN_ROWS:
        raise ValueError(f"وجدنا {len(data)} صفاً صالحاً فقط، ونحتاج {MIN_ROWS} على الأقل.")
    if data["x"].nunique() < 3:
        raise ValueError("عدد السكان متشابه في أغلب الصفوف، ولا يمكن استنتاج علاقة.")
    return data


def fit(x, y, alpha=0.1, iters=1000):
    """انحدار خطي بالنزول التدريجي على x موحّد المقياس، ويعيد (الميل، الثابت) بالمقياس الأصلي."""
    mean, std = x.mean(), x.std() or 1.0
    z = (x - mean) / std
    w = b = 0.0
    for _ in range(iters):
        err = w * z + b - y
        w, b = w - alpha * np.mean(err * z), b - alpha * np.mean(err)
    return float(w / std), float(b - w * mean / std)


def validate(x, y):
    """اختبار «استبعاد مدينة»: نتنبأ بكل مدينة بنموذج لم يرها."""
    n = len(x)
    pred, naive = np.empty(n), np.empty(n)
    for i in range(n):
        keep = np.arange(n) != i
        xk, yk = x[keep], y[keep]
        dx = xk - xk.mean()
        var = np.sum(dx ** 2)
        slope = np.sum(dx * yk) / var if var else 0.0
        pred[i] = yk.mean() + slope * (x[i] - xk.mean())
        naive[i] = yk.mean()
    err = np.abs(pred - y)
    base = np.mean((naive - y) ** 2)
    return {
        "pred": pred,
        "mae": float(err.mean()),
        "naive_mae": float(np.mean(np.abs(naive - y))),
        "margin": float(np.quantile(err, 0.8)),
        "skill": float(1 - np.mean((pred - y) ** 2) / base) if base else 0.0,
    }
