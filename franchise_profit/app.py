"""Franchise Profit: تقدير ربح فرع جديد. التشغيل: streamlit run app.py"""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import model

st.set_page_config(page_title="Franchise Profit", page_icon="🏪", layout="wide",
                   initial_sidebar_state="collapsed")
st.markdown("""
<style>
[data-testid="stMain"] { direction: rtl; text-align: right; }
.js-plotly-plot, [data-testid="stDataFrame"], input, textarea { direction: ltr; }
[data-testid="stMetric"] { border: 1px solid rgba(128,128,128,.25); border-radius: 12px; padding: 14px 18px; }
.block-container { padding-top: 2.5rem; max-width: 1100px; }
</style>
""", unsafe_allow_html=True)


def money(v):
    sign = "-" if v < 0 else ""
    return f"\u2066{sign}${abs(v):,.0f}\u2069"


def sample_data():
    """بيانات توضيحية مولّدة عشوائياً: القيم بالأعداد الفعلية."""
    rng = np.random.default_rng(7)
    pop = rng.uniform(50_000, 230_000, 97).round(-2)
    profit = (1.2 * pop - 40_000 + rng.normal(0, 25_000, pop.size)).round(-2)
    return pd.DataFrame({"Population": pop, "Profit": profit})


st.title("🏪 Franchise Profit")
st.markdown("##### كم سيربح فرعك الجديد؟ تقدير مبني على أداء فروعك الحالية حسب عدد سكان المدينة.")

# ---------- 1) البيانات ----------
with st.container(border=True):
    st.subheader("بياناتك")
    up = st.file_uploader("ارفع ملفاً فيه عمودان: عدد سكان المدينة وربح الفرع (Excel أو CSV أو TXT)",
                          type=["xlsx", "csv", "txt"])
    st.download_button("⬇️ تنزيل ملف نموذجي", sample_data().to_csv(index=False).encode("utf-8-sig"),
                       "franchise_sample.csv", "text/csv")

x_unit, y_unit = 1, 1
try:
    if up is None:
        st.info("**أنت تشاهد بيانات تجريبية** مولّدة للتوضيح، وليست بيانات حقيقية. ارفع ملفك لتتحدث النتائج مباشرة.")
        df, x_col, y_col = sample_data(), "Population", "Profit"
    else:
        df = model.read_file(up.getvalue(), up.name)
        gx, gy = model.guess_columns(list(df.columns))
        # وحدات ملفات مثل data1.txt: السكان والربح بعشرات الآلاف
        small = pd.to_numeric(df.iloc[:, gx], errors="coerce").median() < 1000
        units = {"كما هي": 1, "بالآلاف": 1_000, "بعشرات الآلاف": 10_000, "بالملايين": 1_000_000}
        st.markdown("**تأكد أننا فهمنا ملفك:**")
        c1, c2, c3, c4 = st.columns(4)
        x_col = c1.selectbox("عمود السكان", list(df.columns), index=gx, key=f"x{up.file_id}")
        x_unit = units[c2.selectbox("أرقام السكان مكتوبة", list(units), index=2 if small else 0, key=f"xu{up.file_id}")]
        y_col = c3.selectbox("عمود الربح", list(df.columns), index=gy, key=f"yu{up.file_id}")
        y_unit = units[c4.selectbox("أرقام الربح ($) مكتوبة", list(units), index=2 if small else 0, key=f"yy{up.file_id}")]
        if x_col == y_col:
            raise ValueError("اختر عمودين مختلفين.")
    data = model.clean(df, x_col, y_col)
except Exception as e:
    st.error(f"تعذر تحليل الملف: {e}")
    st.stop()

skipped = len(df) - len(data)
if skipped:
    st.warning(f"تجاهلنا {skipped} صفاً فيه قيم ناقصة أو غير صالحة.")

x = data["x"].to_numpy(float) * x_unit
y = data["y"].to_numpy(float) * y_unit
slope, intercept = model.fit(x, y)
check = model.validate(x, y)

# ---------- 2) النتائج ----------
st.header("الخلاصة")
if check["skill"] >= 0.7:
    st.success("✅ **موثوقية جيدة:** عدد السكان يفسر الجزء الأكبر من اختلاف الأرباح. استخدم التقدير مع دراسة الموقع.")
elif check["skill"] >= 0.4:
    st.warning("⚠️ **موثوقية متوسطة:** التقدير مؤشر أولي فقط، فهناك عوامل أخرى مؤثرة.")
else:
    st.error("⛔ **موثوقية ضعيفة:** عدد السكان وحده لا يكفي هنا. لا تعتمد على هذه التقديرات في القرار.")

a, b, c = st.columns(3)
a.metric("عدد الفروع في البيانات", f"{len(data):,}")
b.metric("كل 10,000 نسمة إضافية", money(slope * 10_000), help="التغير المتوقع في الربح")
c.metric("متوسط خطأ التقدير", money(check["mae"]), help="محسوب على مدن لم يرها النموذج أثناء حسابه")

break_even = -intercept / slope if slope else -1
if slope > 0 and break_even > 0:
    st.markdown(f"**نقطة التعادل التقديرية:** حوالي **{break_even:,.0f}** نسمة. دونها يتوقع النموذج خسارة.")
    if not x.min() <= break_even <= x.max():
        st.caption("هذه النقطة خارج نطاق أعداد السكان في بياناتك، فهي استنتاج غير مؤكد.")
elif slope <= 0:
    st.markdown("**تنبيه:** في بياناتك لا يرتفع الربح مع زيادة عدد السكان.")

# ---------- 3) تقييم مدينة ----------
st.header("قيّم مدينة جديدة")
with st.container(border=True):
    pop = st.number_input("عدد سكان المدينة", min_value=0, value=int(round(np.median(x), -3)), step=5_000,
                          key=f"pop{up.file_id if up else 'sample'}")
    estimate = slope * pop + intercept
    m1, m2, m3 = st.columns(3)
    m1.metric("الربح المتوقع", money(estimate))
    m2.metric("الحد الأدنى المرجّح", money(estimate - check["margin"]))
    m3.metric("الحد الأعلى المرجّح", money(estimate + check["margin"]))
    st.caption("النطاق تقريبي: في نحو 8 من كل 10 مدن اختبرناها كان الخطأ ضمن هذا الهامش.")
    if not x.min() <= pop <= x.max():
        st.warning(f"هذا العدد خارج نطاق بياناتك ({x.min():,.0f} إلى {x.max():,.0f})، فلا تعتمد على التقدير.")

line_x = np.array([x.min(), x.max()])
fig = go.Figure([
    go.Scatter(x=x, y=y, mode="markers", name="فروعك", marker=dict(color="#8A94A6", size=8)),
    go.Scatter(x=line_x, y=slope * line_x + intercept, mode="lines", name="التقدير",
               line=dict(color="#3B5BDB", width=3)),
    go.Scatter(x=[pop], y=[estimate], mode="markers", name="المدينة الجديدة",
               marker=dict(color="#E4572E", size=18, symbol="star")),
])
fig.update_layout(height=430, xaxis_title="عدد السكان", yaxis_title="الربح ($)",
                  margin=dict(l=10, r=10, t=40, b=10), legend=dict(orientation="h", y=1.12))
st.plotly_chart(fig, width="stretch")

# ---------- 4) مقارنة عدة مدن ----------
with st.expander("📋 قارن عدة مدن دفعة واحدة"):
    st.caption("اكتب أو الصق أعداد السكان، كل مدينة في سطر، بدون فواصل الآلاف.")
    text = st.text_area("أعداد السكان", "60000\n120000\n200000")
    try:
        cities = np.array([float(t.replace(",", "")) for t in text.split()])
        if (cities < 0).any() or not np.isfinite(cities).all():
            raise ValueError
    except ValueError:
        st.error("أدخل أرقاماً موجبة فقط.")
        cities = np.array([])
    if cities.size:
        table = pd.DataFrame({"عدد السكان": cities, "الربح المتوقع $": (slope * cities + intercept).round()})
        table["ضمن نطاق البيانات"] = np.where((cities >= x.min()) & (cities <= x.max()), "نعم", "لا")
        table = table.sort_values("الربح المتوقع $", ascending=False)
        st.dataframe(table, hide_index=True, width="stretch")
        st.download_button("⬇️ تنزيل النتائج", table.to_csv(index=False).encode("utf-8-sig"),
                           "city_estimates.csv", "text/csv")

# ---------- 5) إثبات الدقة ----------
with st.expander("🔍 كيف أتأكد أن النتائج صحيحة؟"):
    st.markdown("لكل فرع: أخفيناه، وحسبنا التقدير من بقية الفروع، ثم قارنّاه بربحه الفعلي.")
    q1, q2 = st.columns(2)
    q1.metric("متوسط خطأ النموذج", money(check["mae"]))
    q2.metric("متوسط الخطأ لو خمّنا متوسط الأرباح دائماً", money(check["naive_mae"]))
    proof = pd.DataFrame({"عدد السكان": x, "الربح الفعلي $": y, "التقدير $": check["pred"].round()})
    proof["الفرق $"] = (proof["الربح الفعلي $"] - proof["التقدير $"]).round()
    st.dataframe(proof, hide_index=True, width="stretch", height=300)
    st.caption("التقدير يعتمد على عدد السكان فقط، ولا يشمل الإيجار أو المنافسة أو الموقع.")
