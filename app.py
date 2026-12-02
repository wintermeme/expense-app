import calendar
import datetime as dt
import hmac
import json
import uuid
from collections import Counter
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

import analysis as an
import calc
import receipt
import storage

st.set_page_config(page_title="记账小票", page_icon="🧾", layout="centered")

FONTS = {
    "B": ("Nunito + 系统黑体（默认）", '"Nunito","PingFang SC","Microsoft YaHei","Noto Sans SC",sans-serif',
          "https://fonts.googleapis.com/css2?family=Nunito:wght@400;600;700&display=swap"),
    "A": ("系统圆体", 'ui-rounded,"SF Pro Rounded","Yuanti SC","YouYuan","PingFang SC","Microsoft YaHei",sans-serif', None),
    "C": ("霞鹜文楷", '"LXGW WenKai","Nunito",serif', "https://cdn.jsdelivr.net/npm/lxgw-wenkai-webfont@1.7.0/style.css"),
    "D": ("站酷快乐体", '"ZCOOL KuaiLe","Nunito",sans-serif',
          "https://fonts.googleapis.com/css2?family=Nunito:wght@400;600;700&family=ZCOOL+KuaiLe&display=swap"),
}
KIND_LABEL = {"daily": "日常消耗", "casual": "随手消费", "big": "偶发大件"}
KIND_KEY = {v: k for k, v in KIND_LABEL.items()}
BILL_LABEL = {"amortize": "摊销（房租物业类）", "cash": "按缴费计入（水电气类）"}
BILL_KEY = {v: k for k, v in BILL_LABEL.items()}


def inject_css(font_key):
    _, family, url = FONTS.get(font_key, FONTS["B"])
    imp = f"@import url('{url}');" if url else ""
    st.markdown(f"""<style>
{imp}
html, body, .stApp, .stApp p, .stApp label, .stApp li, .stApp h1, .stApp h2, .stApp h3, .stApp h4,
.stApp button, .stApp input, .stApp textarea, .stApp [data-baseweb="select"] *, .stApp table,
.stApp [data-testid="stMetricValue"], .stApp [data-testid="stCaptionContainer"] {{ font-family: {family} !important; }}
.stApp code, .stApp pre, .stApp pre * {{ font-family: "SFMono-Regular", Menlo, Consolas, "Sarasa Mono SC", "Noto Sans Mono CJK SC", monospace !important; }}
.stApp .stButton > button, .stApp .stDownloadButton > button {{ border-radius: 999px; }}
.st-key-cal [data-testid="stHorizontalBlock"] {{ flex-wrap: nowrap !important; gap: 4px !important; }}
.st-key-cal [data-testid="stColumn"] {{ min-width: 0 !important; flex: 1 1 0 !important; width: auto !important; }}
.st-key-cal button {{ min-height: 3.2rem; padding: 2px 0; border: none; background: transparent; border-radius: 10px; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 0; }}
.st-key-rpcal [data-testid="stHorizontalBlock"] {{ flex-wrap: nowrap !important; gap: 4px !important; }}
.st-key-rpcal [data-testid="stColumn"] {{ min-width: 0 !important; flex: 1 1 0 !important; width: auto !important; }}
.st-key-rpcal button {{ min-height: 2.5rem; padding: 0; border: none; background: transparent; border-radius: 10px; }}
.cal-title {{ text-align: center; font-weight: 600; padding-top: .45rem; }}
.cal-wk {{ text-align: center; font-size: .8rem; opacity: .6; }}
.stApp .rc {{ width: 340px; max-width: 100%; margin: 6px auto 10px; background: #fff; padding: 22px 18px 24px; box-shadow: 0 2px 14px rgba(0,0,0,.22); font-size: 12.5px; line-height: 1.55; }}
.stApp .rc, .stApp .rc div, .stApp .rc span, .stApp .rc b, .stApp .rc table, .stApp .rc th, .stApp .rc td {{ color: #111; font-family: ui-monospace, "SFMono-Regular", Menlo, Consolas, "Sarasa Mono SC", "Noto Sans Mono CJK SC", "Microsoft YaHei", monospace !important; }}
.stApp .rc .rc-title {{ text-align: center; font-size: 15px; font-weight: 700; letter-spacing: .35em; padding: 6px 0 5px 0.35em; border-top: 3px double #111; border-bottom: 3px double #111; }}
.stApp .rc .rc-sub {{ text-align: center; margin: 8px 0; }}
.stApp .rc table {{ width: 100%; border-collapse: collapse; table-layout: fixed; font-variant-numeric: tabular-nums; margin: 0; }}
.stApp .rc col.cq {{ width: 54px; }} .stApp .rc col.cp {{ width: 66px; }} .stApp .rc col.ca {{ width: 58px; }}
.stApp .rc tr, .stApp .rc thead, .stApp .rc tbody {{ border: 0 !important; background: transparent !important; }}
.stApp .rc th, .stApp .rc td {{ border: 0 !important; background: transparent !important; }}
.stApp .rc thead th {{ font-weight: 700; padding: 4px 0; border-top: 1px dashed #111 !important; border-bottom: 1px dashed #111 !important; text-align: right; }}
.stApp .rc td {{ padding: 2px 0; vertical-align: top; text-align: right; overflow-wrap: anywhere; }}
.stApp .rc th:first-child, .stApp .rc td:first-child {{ text-align: left; }}
.stApp .rc tr.rc-store td {{ text-align: left; font-weight: 700; padding-top: 9px; }}
.stApp .rc tr.rc-ex td {{ color: #444; }}
.stApp .rc tr.rc-sub2 td {{ border-top: 1px dotted #111 !important; padding-top: 3px; }}
.stApp .rc td.rc-empty {{ text-align: center; color: #666; padding: 14px 0; }}
.stApp .rc .rc-total {{ display: flex; justify-content: space-between; align-items: baseline; border-top: 1px dashed #111; margin-top: 8px; padding-top: 7px; }}
.stApp .rc .rc-total b {{ font-size: 16px; }}
.stApp .rc .rc-cats {{ margin-top: 7px; color: #333; font-size: 11.5px; line-height: 1.7; }}
.stApp .rc .rc-c {{ white-space: nowrap; margin-right: 1.2em; display: inline-block; }}
.stApp .rc .rc-ft {{ margin-top: 12px; text-align: center; border-top: 3px double #111; border-bottom: 3px double #111; padding: 6px 0; letter-spacing: .08em; }}
[data-testid="stWidgetLabel"] p {{ font-size: 1rem !important; font-weight: 700 !important; color: #2A2E45; padding-left: .55rem; border-left: 4px solid #6F78B8; line-height: 1.25; margin: .55rem 0 .1rem; }}
[data-testid="stCheckbox"] [data-testid="stWidgetLabel"] p, [data-testid="stMetricLabel"] p, [data-testid="stExpander"] [data-testid="stWidgetLabel"] p {{ border-left: 0; padding-left: 0; font-weight: 500 !important; margin: 0; }}
[data-testid="stTextInputRootElement"], [data-testid="stNumberInputContainer"], [data-testid="stSelectbox"] > div > div, [data-testid="stDateInput"] > div > div {{ background: #fff !important; border: 2px solid #8D95CC !important; border-radius: 12px !important; min-height: 2.9rem; }}
[data-testid="stTextInputRootElement"] input, [data-testid="stNumberInputContainer"] input, [data-testid="stSelectbox"] input, [data-testid="stDateInput"] input {{ font-size: 1.05rem !important; font-weight: 600; color: #1B1F3B !important; }}
[data-testid="stTextInputRootElement"] input::placeholder, [data-testid="stNumberInputContainer"] input::placeholder, [data-testid="stSelectbox"] input::placeholder {{ color: #9AA0C0 !important; font-weight: 400; }}
[data-testid="stTextInputRootElement"]:focus-within, [data-testid="stNumberInputContainer"]:focus-within, [data-testid="stSelectbox"] > div > div:focus-within, [data-testid="stDateInput"] > div > div:focus-within {{ border-color: #6F78B8 !important; box-shadow: 0 0 0 3px rgba(111,120,184,.28); }}
button[role="radio"] {{ font-size: .85rem; padding: .1rem .7rem; min-height: 1.9rem; border-radius: 999px; background: rgba(111,120,184,.12); border: 1px solid rgba(111,120,184,.4); }}
@media (prefers-color-scheme: dark) {{
  [data-testid="stWidgetLabel"] p {{ color: #E6E8F2; border-left-color: #8E96DC; }}
  [data-testid="stTextInputRootElement"], [data-testid="stNumberInputContainer"], [data-testid="stSelectbox"] > div > div, [data-testid="stDateInput"] > div > div {{ background: #2A2E3F !important; border-color: #7681C4 !important; }}
  [data-testid="stTextInputRootElement"] input, [data-testid="stNumberInputContainer"] input, [data-testid="stSelectbox"] input, [data-testid="stDateInput"] input {{ color: #F1F2FA !important; }}
  [data-testid="stTextInputRootElement"] input::placeholder, [data-testid="stNumberInputContainer"] input::placeholder, [data-testid="stSelectbox"] input::placeholder {{ color: #8088B0 !important; }}
  button[role="radio"] {{ background: rgba(142,150,220,.16); border-color: rgba(142,150,220,.5); }}
}}
.stApp [data-baseweb="tab-list"] {{ gap: 4px; overflow-x: auto; }}
.block-container {{ padding-top: 4.5rem; max-width: 760px; }}
@media (max-width: 640px) {{
  .stApp [data-baseweb="tab-list"] {{ position: fixed; bottom: 0; left: 0; right: 0; z-index: 999;
    padding: 6px 8px calc(6px + env(safe-area-inset-bottom)); border-top: 0.5px solid rgba(128,128,160,.35); background: #EFF0F7; }}
  .block-container {{ padding-bottom: 6rem; }}
}}
@media (max-width: 640px) and (prefers-color-scheme: dark) {{ .stApp [data-baseweb="tab-list"] {{ background: #171923; }} }}
</style>""", unsafe_allow_html=True)


def uid():
    return dt.datetime.now().strftime("%Y%m%d") + "-" + uuid.uuid4().hex[:6]


def num(x):
    try:
        if x is None or pd.isna(x):
            return None
        return float(x)
    except (TypeError, ValueError):
        return None


def txt(x):
    return "" if x is None or (isinstance(x, float) and pd.isna(x)) else str(x).strip()


def write(mutator, msg="update"):
    try:
        storage.update(mutator, msg)
        return True
    except Exception as e:
        st.error(f"保存失败：{e}")
        return False


def gate():
    conf = storage.github_conf()
    try:
        pw = st.secrets.get("APP_PASSWORD")
    except Exception:
        pw = None
    if conf and not pw:
        st.error("已连接 GitHub 数据仓库，但 Secrets 里没有设置 APP_PASSWORD。为了保护账本，应用已停止，请先设置密码。")
        st.stop()
    if not pw or st.session_state.get("ok"):
        return
    st.title("🧾 记账小票")
    x = st.text_input("访问密码", type="password")
    if x:
        if hmac.compare_digest(x, str(pw)):
            st.session_state["ok"] = True
            st.rerun()
        else:
            st.error("密码不对")
    st.stop()


def mk_item(item, brand, cat, qty, unit, amount, big):
    qty = num(qty)
    it = {"id": uid(), "item": txt(item) or cat, "brand": txt(brand), "category": cat,
          "amount": round(float(amount), 2), "big": bool(big)}
    if qty and qty > 0 and calc.unit_info(unit):
        it["qty"], it["unit"] = qty, unit
    return it


def parse_qty(s):
    s = txt(s)
    if not s:
        return None, None
    try:
        v = float(s)
    except ValueError:
        return None, "数量要填数字"
    return (v if v > 0 else None), None


# ---------- 历史记忆：店铺、品牌、物品、数量都从已有记录里统计，不用另外存 ----------
def hist(d, raw=False):
    """常用内容统计：店铺、物品、品牌、分类、单位、数量，都从已有记录里算，按用得多少排序。"""
    sc, bc, ic, cc, uc = Counter(), Counter(), Counter(), Counter(), Counter()
    ibr, icat, iunit, iqty, bqty = {}, {}, {}, {}, {}
    for o in d["orders"]:
        if o.get("store"):
            sc[o["store"]] += 1
        for i in o["items"]:
            if i["category"] == "交通":
                continue
            it, br = i["item"], i.get("brand", "")
            ic[it] += 1
            cc[i["category"]] += 1
            icat.setdefault(it, Counter())[i["category"]] += 1
            if br:
                bc[br] += 1
                ibr.setdefault(it, Counter())[br] += 1
            if i.get("unit"):
                uc[i["unit"]] += 1
                iunit.setdefault(it, Counter())[i["unit"]] += 1
            if i.get("qty"):
                iqty.setdefault(it, Counter())[i["qty"]] += 1
                bqty.setdefault((it, br), Counter())[i["qty"]] += 1
    hid = {} if raw else d.get("hidden", {})
    hs, hb, hi = set(hid.get("stores", [])), set(hid.get("brands", [])), set(hid.get("items", []))
    top = lambda c: [k for k, _ in c.most_common()]
    return {"stores": [k for k in top(sc) if k not in hs],
            "brands": [k for k in top(bc) if k not in hb],
            "items": [k for k in top(ic) if k not in hi],
            "ibrands": {k: [b for b in top(v) if b not in hb] for k, v in ibr.items()},
            "cats": top(cc), "icats": {k: top(v) for k, v in icat.items()},
            "units": top(uc), "iunits": {k: top(v) for k, v in iunit.items()},
            "iqtys": {k: top(v) for k, v in iqty.items()}, "bqtys": {k: top(v) for k, v in bqty.items()}}


TRANSPORT = ["地铁", "公交", "打车", "共享单车", "高铁火车", "飞机", "其他"]


def transport_hist(d, raw=False):
    cnt, amts = Counter(), {}
    for o in d["orders"]:
        for i in o["items"]:
            if i["category"] == "交通":
                cnt[i["item"]] += 1
                amts.setdefault(i["item"], Counter())[i["amount"]] += 1
    tools = [k for k, _ in cnt.most_common()]
    tools = tools + [t for t in TRANSPORT if t not in tools]
    hid = set() if raw else set(d.get("hidden", {}).get("tools", []))
    return [t for t in tools if t not in hid], {k: [a for a, _ in v.most_common()] for k, v in amts.items()}


BILL_PRESET = ["房租", "物业", "电费", "水费", "燃气", "网费", "话费"]


def option_pool(d):
    """所有下拉选项（含已隐藏的），给设置页的「下拉选项管理」用。"""
    h = hist(d, raw=True)
    return {"stores": h["stores"], "items": h["items"], "brands": h["brands"],
            "tools": transport_hist(d, raw=True)[0],
            "bills": sorted({b["name"] for b in d["bills"]} | set(BILL_PRESET)),
            "income": list(dict.fromkeys(x["source"] for x in d["income"]))}


def unhide(d, grp, vals):
    """用户又记了一次已经删掉的选项，就让它回到下拉里。"""
    hid = d.get("hidden", {})
    for v in vals:
        if v and v in hid.get(grp, []):
            hid[grp].remove(v)


def run_js(html):
    """在页面里执行一小段脚本；新版 Streamlit 用 st.iframe，旧版退回 components.html。"""
    if hasattr(st, "iframe"):
        st.iframe(html, height=1)
    else:
        components.html(html, height=0)


def chips(options, target, n=6, fmt=None):
    """输入框下面的「常用」小按钮：点一下才把内容填进上面的输入框，不会自动填。"""
    ops = list(dict.fromkeys(o for o in options if o not in (None, "")))[:n]
    if not ops:
        return
    k = target + "_chip"

    def fill():
        v = st.session_state.get(k)
        if v is not None:
            st.session_state[target] = v
            st.session_state[k] = None

    kw = dict(selection_mode="single", key=k, on_change=fill, format_func=fmt or str, label_visibility="collapsed")
    try:
        st.pills("常用", ops, wrap=True, **kw)
    except TypeError:
        st.pills("常用", ops, **kw)


def field(label, options, key, placeholder="点这里输入", init=None, n=6):
    """可以打字的输入框：打几个字，记录里有一样的就弹出匹配的选项；没有就回车加入新的。下面一排是常用内容。
    不会自动填写，内容完全由你自己输入或点选。"""
    ss = st.session_state
    base = [o for o in dict.fromkeys(options) if o]
    if key + "_sel" not in ss:
        ss[key + "_sel"] = ss.get(key, init) or None
    cur = ss[key + "_sel"]
    st.selectbox(label, base + ([cur] if cur and cur not in base else []), index=None, accept_new_options=True,
                 placeholder=placeholder, key=key + "_sel")
    chips(base, key + "_sel", n)
    ss[key] = txt(ss[key + "_sel"]) or None
    return ss[key]


def num_field(label, key, options=(), fmt="%g", step=1.0, placeholder="", init=None):
    """数字输入框 + 下面一排常用数字。"""
    ss = st.session_state
    if init not in (None, ""):
        try:
            ss.setdefault(key, float(init))
        except (TypeError, ValueError):
            pass
    st.number_input(label, min_value=0.0, value=None, step=step, format=fmt, placeholder=placeholder, key=key)
    chips(list(options), key, 4, fmt=lambda x: f"{x:g}")


def unit_field(key, units, init=None):
    ss = st.session_state
    if init and key not in ss:
        ss[key] = init
    st.selectbox("单位", calc.UNIT_LIST, index=None, placeholder="选择单位", key=key)
    chips(units, key, 3)


def item_fields(p, init, d, refund=False):
    """竖着排的一件商品表单。所有框都是空的，下面的「常用」按钮点一下才会填入。"""
    ss, H, cats = st.session_state, hist(d), list(d["categories"])
    if init.get("cat") in cats:
        ss.setdefault(p + "cat", init["cat"])
    ss.setdefault(p + "big", bool(init.get("big")))
    if init.get("amount") is not None:
        ss.setdefault(p + "amount", float(init["amount"]))
    cur = field("物品", H["items"], p + "item", "输入物品名称", init.get("item"), n=8)
    ib = H["ibrands"].get(cur, [])
    field("品牌（可不填）", ib + [b for b in H["brands"] if b not in ib], p + "brand", "输入品牌", init.get("brand"))
    st.selectbox("分类", cats, index=None, placeholder="选择分类", key=p + "cat")
    ic = [c for c in H["icats"].get(cur, []) if c in cats]
    chips(ic + [c for c in H["cats"] if c in cats and c not in ic], p + "cat", 5)
    br = txt(ss.get(p + "brand"))
    qs = H["bqtys"].get((cur, br or ""), []) + [q for q in H["iqtys"].get(cur, [])]
    num_field("数量（可不填）", p + "qty", qs, placeholder="可不填", init=init.get("qty"))
    unit_field(p + "unit", H["iunits"].get(cur, []) + [u for u in H["units"] if u not in H["iunits"].get(cur, [])], init.get("unit"))
    st.number_input("金额（元）", min_value=0.0, value=None, step=0.5, format="%.2f", placeholder="0.00", key=p + "amount")
    st.checkbox("偶发大件，不计入日均", key=p + "big")
    if refund:
        ss.setdefault(p + "rmode", init.get("rmode", "无退款"))
        st.selectbox("退款", ["无退款", "全额退款", "部分退款"], key=p + "rmode")
        if ss[p + "rmode"] == "部分退款":
            if init.get("ramt") is not None:
                ss.setdefault(p + "ramt", float(init["ramt"]))
            st.number_input("退款金额（元）", min_value=0.0, value=None, step=0.5, format="%.2f",
                            placeholder="退了多少钱", key=p + "ramt")


NOKB = r"""<script>
(function () {
  var P = window.parent, doc = P.document;
  P.__marked = __MARKED__;
  function persistent() {
    if (window.__nokb) return;
    window.__nokb = 1;
    var SEL = 'input[role=combobox], [data-testid=stSelectbox] input, [data-baseweb=select] input, [data-testid=stDateInput] input';
    var BOX = '[data-testid=stSelectbox], [data-baseweb=select], [data-testid=stDateInput]';
    var TYPE = '[data-testid=stMultiSelect], [class*="st-key-"][class*="_sel"]';
    var NAMES = {january:1,february:2,march:3,april:4,may:5,june:6,july:7,august:8,september:9,october:10,november:11,december:12};
    function fix() {
      document.querySelectorAll(SEL).forEach(function (i) {
        if (i.closest(TYPE)) return;
        if (i.getAttribute('inputmode') !== 'none') i.setAttribute('inputmode', 'none');
        if (!i.readOnly && !i.closest('[data-testid=stDateInput]')) i.readOnly = true;
      });
    }
    function early(e) {
      var t = e.target;
      if (t && t.closest) {
        var b = t.closest(BOX);
        if (b && !t.closest(TYPE)) b.querySelectorAll('input').forEach(function (i) { i.setAttribute('inputmode', 'none'); });
      }
    }
    function iso(label) {
      var y, mo, d, m = label.match(/(\d{4})\s*年\s*(\d{1,2})\s*月\s*(\d{1,2})\s*日/);
      if (m) { y = m[1]; mo = m[2]; d = m[3]; }
      else {
        m = label.match(/([A-Za-z]+)\.?\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(\d{4})/);
        if (!m || !NAMES[m[1].toLowerCase()]) return null;
        mo = NAMES[m[1].toLowerCase()]; d = m[2]; y = m[3];
      }
      return y + '-' + ('0' + mo).slice(-2) + '-' + ('0' + d).slice(-2);
    }
    function markDays() {
      var set = window.__marked || [];
      document.querySelectorAll('[role=gridcell] [role=button][aria-label]').forEach(function (b) {
        var key = iso(b.getAttribute('aria-label') || '');
        var has = !!key && set.indexOf(key) >= 0;
        var sel = b.hasAttribute('data-selected');
        b.style.background = has && !sel ? 'rgba(111,120,184,.32)' : '';
        b.style.fontWeight = has ? '700' : '';
        b.style.borderRadius = has && !sel ? '6px' : '';
        b.style.boxShadow = b.hasAttribute('data-today') && !sel ? 'inset 0 0 0 1.5px #6F78B8' : '';
      });
    }
    window.__markDays = markDays;
    function enterPicksMatch(e) {
      if (e.key !== 'Enter') return;
      var t = e.target;
      if (!t || !t.getAttribute || t.getAttribute('role') !== 'combobox' || !t.closest(TYPE)) return;
      var opts = document.querySelectorAll('[role=option]');
      var typed = (t.value || '').trim();
      if (opts.length > 1 && typed) {
        var first = opts[0].textContent.trim();
        if (first !== typed && first.slice(-typed.length) === typed) {
          e.preventDefault();
          e.stopPropagation();
          opts[1].click();
        }
      }
    }
    document.addEventListener('keydown', enterPicksMatch, true);
    document.addEventListener('touchstart', early, true);
    document.addEventListener('mousedown', early, true);
    new MutationObserver(function () { fix(); markDays(); }).observe(document.body, {childList: true, subtree: true});
    fix(); markDays();
  }
  if (P.__nokb) {
    if (P.__markDays) P.__markDays();
  } else {
    try { var s = doc.createElement('script'); s.textContent = '(' + persistent.toString() + ')();'; doc.head.appendChild(s); } catch (e) {}
  }
})();
</script>"""


def read_item(p, cats):
    ss = st.session_state
    if not ss.get(p + "cat"):
        return None, "请选择分类"
    if not ss.get(p + "amount"):
        return None, "请先填写金额"
    q, err = parse_qty(ss.get(p + "qty"))
    if err:
        return None, err
    if q and not ss.get(p + "unit"):
        return None, "填了数量，请选择单位"
    return mk_item(ss.get(p + "item"), ss.get(p + "brand"), ss[p + "cat"], q,
                   ss.get(p + "unit"), ss[p + "amount"], ss.get(p + "big")), None


def commit_order(day, store, items, extras, draft_id=None):
    order = {"id": uid(), "date": str(day), "store": txt(store), "extras": extras, "items": items}

    def mut(d):
        d["orders"].append(order)
        unhide(d, "stores", [order["store"]])
        unhide(d, "items", [i["item"] for i in items])
        unhide(d, "brands", [i["brand"] for i in items])
        if draft_id:
            d["drafts"] = [x for x in d["drafts"] if x["id"] != draft_id]
    return write(mut, "add order")


def save_draft(kind, form, draft_id):
    rec = {"id": draft_id, "kind": kind, "updated": dt.datetime.now().strftime("%m-%d %H:%M"), "form": form}
    return write(lambda d: d.__setitem__("drafts", [x for x in d["drafts"] if x["id"] != draft_id] + [rec]), "save draft")


def extras_of(ship, other, disc):
    return [{"name": k, "amount": v} for k, v in (("运费", ship), ("杂费", other), ("优惠", -(disc or 0))) if v]


def frag_rerun():
    """弹窗内只刷新弹窗本身；万一不在弹窗里，退回整页刷新。"""
    try:
        st.rerun(scope="fragment")
    except st.errors.StreamlitAPIException:
        st.rerun()


def clear_dlg():
    for k in [k for k in st.session_state if k.startswith("dlg_")]:
        del st.session_state[k]


# ---------- 弹窗 ----------
@st.dialog("记一件")
def dlg_one():
    ss, d = st.session_state, st.session_state["data"]
    init, H, cats = ss.get("dlg_init", {}), hist(d), list(d["categories"])
    ss.setdefault("dlg_o_date", dt.date.fromisoformat(init["date"]) if init.get("date") else ss["today"])
    st.date_input("日期", key="dlg_o_date")
    field("店铺（可不填）", H["stores"], "dlg_o_store", "输入店铺", init.get("store"))
    item_fields("dlg_o_", init, d)
    with st.expander("附加费用（运费、杂费、优惠）"):
        ss.setdefault("dlg_o_ship", init.get("ship") or 0.0)
        ss.setdefault("dlg_o_other", init.get("other") or 0.0)
        ss.setdefault("dlg_o_disc", init.get("disc") or 0.0)
        st.number_input("运费", min_value=0.0, step=1.0, key="dlg_o_ship")
        st.number_input("打包等杂费", min_value=0.0, step=1.0, key="dlg_o_other")
        st.number_input("优惠减免", min_value=0.0, step=1.0, key="dlg_o_disc")
    c1, c2 = st.columns(2)
    if c1.button("保存", type="primary", width="stretch"):
        it, err = read_item("dlg_o_", cats)
        if err:
            st.warning(err)
        elif commit_order(ss["dlg_o_date"], ss.get("dlg_o_store"), [it],
                          extras_of(ss["dlg_o_ship"], ss["dlg_o_other"], ss["dlg_o_disc"]), ss.get("dlg_draft")):
            ss["flash"] = "已记录 ✓"
            st.rerun()
    if c2.button("存草稿", width="stretch"):
        ss["dlg_draft"] = ss.get("dlg_draft") or uid()
        p = "dlg_o_"
        form = {"date": str(ss[p + "date"]), "store": ss.get(p + "store"), "item": ss.get(p + "item"), "brand": ss.get(p + "brand"),
                "cat": ss.get(p + "cat"), "qty": ss.get(p + "qty"), "unit": ss.get(p + "unit"), "amount": ss.get(p + "amount"),
                "big": ss.get(p + "big"), "ship": ss["dlg_o_ship"], "other": ss["dlg_o_other"], "disc": ss["dlg_o_disc"]}
        if save_draft("one", form, ss["dlg_draft"]):
            ss["flash"] = "已存入草稿箱"
            st.rerun()


@st.dialog("记多件")
def dlg_multi():
    ss, d = st.session_state, st.session_state["data"]
    init, H, cats = ss.get("dlg_init", {}), hist(d), list(d["categories"])
    ss.setdefault("dlg_m_date", dt.date.fromisoformat(init["date"]) if init.get("date") else ss["today"])
    st.date_input("日期", key="dlg_m_date")
    field("店铺（填一次，整单共用）", H["stores"], "dlg_m_store", "输入店铺", init.get("store"))
    items = ss["dlg_m_items"]

    def autosave():
        ss["dlg_draft"] = ss.get("dlg_draft") or uid()
        form = {"date": str(ss["dlg_m_date"]), "store": ss.get("dlg_m_store"), "items": ss["dlg_m_items"],
                "ship": ss.get("dlg_m_ship", 0.0), "other": ss.get("dlg_m_other", 0.0), "disc": ss.get("dlg_m_disc", 0.0)}
        return save_draft("multi", form, ss["dlg_draft"])

    if items:
        st.markdown(f"**已加入 {len(items)} 件，商品合计 ¥{sum(i['amount'] for i in items):.2f}**")
        for it in items:
            a, b = st.columns([6, 1])
            a.write(f"{it['item']}{'·' + it['brand'] if it['brand'] else ''}　¥{it['amount']:.2f}")
            if b.button("✕", key="dlg_mdel_" + it["id"]):
                ss["dlg_m_items"] = [x for x in items if x["id"] != it["id"]]
                autosave()
                frag_rerun()
    st.divider()
    st.markdown("**添加一件商品**")
    p = f"dlg_m{ss['dlg_m_c']}_"
    item_fields(p, {}, d)
    if st.button("加入这一件", width="stretch"):
        it, err = read_item(p, cats)
        if err:
            st.warning(err)
        else:
            ss["dlg_m_items"] = items + [it]
            ss["dlg_m_c"] += 1
            autosave()
            frag_rerun()
    st.divider()
    st.markdown("**整单的附加费用**")
    st.caption("会按每件商品的金额比例分摊到每一件上")
    ss.setdefault("dlg_m_ship", init.get("ship") or 0.0)
    ss.setdefault("dlg_m_other", init.get("other") or 0.0)
    ss.setdefault("dlg_m_disc", init.get("disc") or 0.0)
    st.number_input("运费", min_value=0.0, step=1.0, key="dlg_m_ship")
    st.number_input("打包等杂费", min_value=0.0, step=1.0, key="dlg_m_other")
    st.number_input("优惠减免", min_value=0.0, step=1.0, key="dlg_m_disc")
    c1, c2 = st.columns(2)
    if c1.button("提交订单", type="primary", width="stretch"):
        if not items:
            st.warning("还没有加入任何商品")
        elif ss.get(p + "amount"):
            st.warning("上面还有一件填了金额但没加入，请先点「加入这一件」")
        elif commit_order(ss["dlg_m_date"], ss.get("dlg_m_store"), items,
                          extras_of(ss["dlg_m_ship"], ss["dlg_m_other"], ss["dlg_m_disc"]), ss.get("dlg_draft")):
            ss["flash"] = f"已记录订单，共 {len(items)} 件 ✓"
            st.rerun()
    if c2.button("存草稿", width="stretch"):
        if autosave():
            ss["flash"] = "已存入草稿箱"
            st.rerun()


@st.dialog("记交通")
def dlg_transport():
    ss, d = st.session_state, st.session_state["data"]
    tools, amts = transport_hist(d)
    ss.setdefault("dlg_t_date", ss["today"])
    st.date_input("日期", key="dlg_t_date")
    tool = field("交通工具", tools, "dlg_t_tool", "输入交通工具", n=8)
    num_field("金额（元）", "dlg_t_amount", amts.get(tool, []), fmt="%.2f", step=0.5, placeholder="0.00")
    if st.button("保存", type="primary", width="stretch"):
        tool = txt(ss.get("dlg_t_tool"))
        if not tool or not ss.get("dlg_t_amount"):
            st.warning("请填写交通工具和金额")
        else:
            order = {"id": uid(), "date": str(ss["dlg_t_date"]), "store": "", "extras": [],
                     "items": [{"id": uid(), "item": tool, "brand": "", "category": "交通",
                                "amount": round(float(ss["dlg_t_amount"]), 2), "big": False}]}

            def mut(dd):
                dd["categories"].setdefault("交通", {"kind": "casual"})
                dd["orders"].append(order)
                unhide(dd, "tools", [tool])
            if write(mut, "add transport"):
                ss["flash"] = "已记录交通 ✓"
                st.rerun()


@st.dialog("编辑这一件")
def dlg_edit(rid):
    ss, d = st.session_state, st.session_state["data"]
    cats = list(d["categories"])
    r = next((x for x in an.records(d) if x["id"] == rid), None)
    if r is None:
        st.info("这条记录已不存在")
        return
    init = {"item": r["item"], "brand": r["brand"], "cat": r["category"], "unit": r["unit"], "amount": r["amount"],
            "qty": r["qty"] or None, "big": r["kind"] == "big" and r["category"] in d["categories"]
            and d["categories"][r["category"]].get("kind") != "big"}
    rf0 = r["refund"]
    init["rmode"] = "全额退款" if rf0 > 0 and rf0 >= r["amount"] - 1e-9 else ("部分退款" if rf0 > 0 else "无退款")
    init["ramt"] = rf0 if 0 < rf0 < r["amount"] else None
    st.caption(f"{r['date']}　{r['store']}")
    item_fields("dlg_e_", init, d, refund=True)
    c1, c2 = st.columns(2)
    if c1.button("保存修改", type="primary", width="stretch"):
        it, err = read_item("dlg_e_", cats)
        rf = 0.0
        if not err:
            rm = ss.get("dlg_e_rmode", "无退款")
            if rm == "全额退款":
                rf = it["amount"]
            elif rm == "部分退款":
                rf = round(float(ss.get("dlg_e_ramt") or 0), 2)
                if not 0 < rf <= it["amount"]:
                    err = "部分退款金额要大于 0，且不能超过商品金额"
        if err:
            st.warning(err)
        else:
            def mut(dd):
                for o in dd["orders"]:
                    for x in o["items"]:
                        if x["id"] == rid:
                            x.update(item=it["item"], brand=it["brand"], category=it["category"],
                                     amount=it["amount"], big=it["big"])
                            if rf > 0:
                                x["refund"] = rf
                            else:
                                x.pop("refund", None)
                            x.pop("qty", None)
                            x.pop("unit", None)
                            if "qty" in it:
                                x["qty"], x["unit"] = it["qty"], it["unit"]
            if write(mut, "edit item"):
                ss["flash"] = "已保存修改"
                st.rerun()
    if not ss.get("dlg_e_confirm"):
        if c2.button("删除这件", width="stretch"):
            ss["dlg_e_confirm"] = True
            frag_rerun()
    else:
        st.warning("确定删除这一件吗？")
        d1, d2 = st.columns(2)
        if d1.button("确认删除", type="primary", width="stretch"):
            def mut(dd):
                for o in dd["orders"]:
                    o["items"] = [x for x in o["items"] if x["id"] != rid]
                dd["orders"] = [o for o in dd["orders"] if o["items"]]
            if write(mut, "delete item"):
                ss["flash"] = "已删除"
                st.rerun()
        if d2.button("取消", width="stretch"):
            ss["dlg_e_confirm"] = False
            frag_rerun()


@st.dialog("添加比价选项")
def dlg_cmp():
    ss, d = st.session_state, st.session_state["data"]
    H = hist(d)
    field("品牌", H["brands"], "dlg_c_brand", "输入品牌")
    st.number_input("价格（元）", min_value=0.0, value=None, step=0.5, format="%.2f", key="dlg_c_price")
    st.number_input("数量", min_value=0.0, value=None, step=1.0, key="dlg_c_qty")
    unit_field("dlg_c_unit", H["units"])
    if st.button("添加", type="primary", width="stretch"):
        if not ss.get("dlg_c_price") or not ss.get("dlg_c_qty") or not ss.get("dlg_c_unit"):
            st.warning("价格、数量、单位都要填")
        else:
            ss["cmp_opts"].append({"brand": txt(ss.get("dlg_c_brand")), "price": ss["dlg_c_price"],
                                   "qty": ss["dlg_c_qty"], "unit": ss["dlg_c_unit"]})
            st.rerun()


@st.dialog("记缴费")
def dlg_bill():
    ss, d = st.session_state, st.session_state["data"]
    names = [n for n in option_pool(d)["bills"] if n not in d.get("hidden", {}).get("bills", [])]
    ss.setdefault("dlg_b_date", ss["today"])
    nm = field("名称", names, "dlg_b_name", "输入缴费名称", n=8)
    st.date_input("缴费日期", key="dlg_b_date")
    past = Counter(b["amount"] for b in d["bills"] if b["name"] == nm)
    num_field("金额（元）", "dlg_b_amt", [a for a, _ in past.most_common()], fmt="%.2f", step=10.0, placeholder="0.00")
    if st.button("保存", type="primary", width="stretch"):
        if not txt(ss.get("dlg_b_name")) or not ss.get("dlg_b_amt"):
            st.warning("请填写名称和金额")
        else:
            rec = {"id": uid(), "name": txt(ss["dlg_b_name"]), "date": str(ss["dlg_b_date"]), "amount": float(ss["dlg_b_amt"])}
            def mut(dd):
                dd["bills"].append(rec)
                unhide(dd, "bills", [rec["name"]])
            if write(mut, "add bill"):
                ss["flash"] = "已记录缴费 ✓"
                st.rerun()


@st.dialog("记收入")
def dlg_income():
    ss, d = st.session_state, st.session_state["data"]
    srcs = [n for n in option_pool(d)["income"] if n not in d.get("hidden", {}).get("income", [])]
    ss.setdefault("dlg_i_date", ss["today"])
    sr = field("来源", srcs, "dlg_i_src", "输入来源，比如工资")
    st.date_input("日期", key="dlg_i_date")
    past = Counter(x["amount"] for x in d["income"] if x["source"] == sr)
    num_field("金额（元）", "dlg_i_amt", [a for a, _ in past.most_common()], fmt="%.2f", step=100.0, placeholder="0.00")
    if st.button("保存", type="primary", width="stretch"):
        if not ss.get("dlg_i_amt"):
            st.warning("请填写金额")
        else:
            rec = {"id": uid(), "source": txt(ss.get("dlg_i_src")) or "收入", "date": str(ss["dlg_i_date"]),
                   "amount": float(ss["dlg_i_amt"])}
            def mut(dd):
                dd["income"].append(rec)
                unhide(dd, "income", [rec["source"]])
            if write(mut, "add income"):
                ss["flash"] = "已记录收入 ✓"
                st.rerun()


def track_hist(d):
    """追踪用的常用内容：从订单和已有的追踪里统计物品、品牌、规格。"""
    ic, bi, si, sp, ui, ub, ua = Counter(), {}, {}, {}, {}, Counter(), Counter()
    hid = d.get("hidden", {})

    def feed(item, brand, qty, unit):
        ic[item] += 1
        if brand:
            bi.setdefault(item, Counter())[brand] += 1
            ub[brand] += 1
        if qty:
            si.setdefault(item, Counter())[qty] += 1
            sp.setdefault((item, brand or ""), Counter())[qty] += 1
        if unit:
            ui.setdefault(item, Counter())[unit] += 1
            ua[unit] += 1
    for o in d["orders"]:
        for i in o["items"]:
            if i["category"] != "交通":
                feed(i["item"], i.get("brand", ""), i.get("qty"), i.get("unit"))
    for t in d["trackers"]:
        feed(t["item"], t.get("brand", ""), t.get("qty"), t.get("unit"))
    top = lambda c: [k for k, _ in c.most_common()]
    return {"items": [x for x in top(ic) if x not in hid.get("items", [])],
            "brands": {k: top(v) for k, v in bi.items()}, "all_brands": [x for x in top(ub) if x not in hid.get("brands", [])],
            "sizes": {k: top(v) for k, v in si.items()}, "pair_sizes": {k: top(v) for k, v in sp.items()},
            "units": {k: top(v) for k, v in ui.items()}, "all_units": top(ua)}


@st.dialog("新增用量追踪")
def dlg_track_add():
    ss, d = st.session_state, st.session_state["data"]
    TH = track_hist(d)
    item = field("物品", TH["items"], "dlg_k_item", "输入物品名称", n=8)
    ib = TH["brands"].get(item, [])
    brand = field("品牌（可不填）", ib + [b for b in TH["all_brands"] if b not in ib], "dlg_k_brand", "输入品牌")
    qs = TH["pair_sizes"].get((item, brand or ""), []) + TH["sizes"].get(item, [])
    num_field("这一包/瓶的量（可不填）", "dlg_k_qty", qs, placeholder="比如 500")
    iu = TH["units"].get(item, [])
    unit_field("dlg_k_unit", iu + [u for u in TH["all_units"] if u not in iu])
    st.number_input("价格（元，可不填）", min_value=0.0, value=None, step=0.5, format="%.2f", placeholder="可不填", key="dlg_k_price")
    ss.setdefault("dlg_k_start", ss["today"])
    st.date_input("开始使用的日期", key="dlg_k_start")
    if st.button("加入追踪", type="primary", width="stretch"):
        q, err = parse_qty(ss.get("dlg_k_qty"))
        if not item:
            st.warning("请填写物品名称")
        elif err or (q and not ss.get("dlg_k_unit")):
            st.warning(err or "填了数量，请选择单位")
        else:
            rec = {"id": uid(), "item": item, "brand": brand or "", "start": str(ss["dlg_k_start"]), "end": None}
            if q:
                rec["qty"], rec["unit"] = q, ss["dlg_k_unit"]
            if ss.get("dlg_k_price"):
                rec["amount"] = round(float(ss["dlg_k_price"]), 2)
            if write(lambda dd: dd["trackers"].append(rec), "add tracker"):
                ss["flash"] = "已加入追踪"
                st.rerun()


@st.dialog("已用完")
def dlg_track_done(tid):
    ss, d = st.session_state, st.session_state["data"]
    t = next((x for x in d["trackers"] if x["id"] == tid), None)
    if t is None:
        st.info("这条记录已不存在")
        return
    ss.setdefault("dlg_d_date", dt.date.fromisoformat(t["end"]) if t.get("end") else ss["today"])
    st.write(f"「{t['item']}」从 {t['start']} 开始用")
    st.date_input("用完的日期", key="dlg_d_date")
    if st.button("保存", type="primary", width="stretch"):
        if str(ss["dlg_d_date"]) < t["start"]:
            st.warning("用完的日期不能早于开始使用的日期")
        else:
            def mut(dd):
                for x in dd["trackers"]:
                    if x["id"] == tid:
                        x["end"] = str(ss["dlg_d_date"])
            if write(mut, "tracker done"):
                ss["flash"] = "已记录"
                st.rerun()


@st.dialog("确认删除")
def dlg_confirm(kind, rid, label):
    st.write(f"确定删除「{label}」吗？")
    c1, c2 = st.columns(2)
    if c1.button("确认删除", type="primary", width="stretch"):
        if write(lambda d: d.__setitem__(kind, [x for x in d[kind] if x["id"] != rid]), "delete " + kind):
            st.session_state["flash"] = "已删除"
            st.rerun()
    if c2.button("取消", width="stretch"):
        st.rerun()


def open_one(init=None, draft=None):
    clear_dlg()
    st.session_state["dlg_init"], st.session_state["dlg_draft"] = init or {}, draft
    dlg_one()


def open_multi(init=None, draft=None):
    clear_dlg()
    ss = st.session_state
    ss["dlg_init"], ss["dlg_draft"] = init or {}, draft
    ss["dlg_m_items"], ss["dlg_m_c"] = list((init or {}).get("items", [])), 0
    dlg_multi()


def month_end(y, m):
    return dt.date(y, m, calendar.monthrange(y, m)[1])


def open_plain(fn, *args):
    clear_dlg()
    fn(*args)


def lbl(r):
    s = f"{r['item']}{'·' + r['brand'] if r['brand'] else ''}"
    return s + (f"（已退 {r['refund']:.2f}）" if r["refund"] else "")


gate()
if "data" not in st.session_state:
    try:
        st.session_state["data"], st.session_state["sha"] = storage.load()
    except Exception as e:
        st.error(f"读取数据失败：{e}")
        st.stop()
data = st.session_state["data"]
S = data["settings"]
inject_css(S.get("font", "B"))
run_js(NOKB.replace("__MARKED__", json.dumps(sorted({o["date"] for o in data["orders"]} | {b["date"] for b in data["bills"]}))))
try:
    today = dt.datetime.now(ZoneInfo(S.get("tz", "Asia/Shanghai"))).date()
except Exception:
    today = dt.date.today()
st.session_state["today"] = today
st.session_state.setdefault("cmp_opts", [])
if st.session_state.get("flash"):
    st.toast(st.session_state.pop("flash"))
cats = list(data["categories"])
recs = an.records(data)

def calendar_pick():
    """月历：记过账的日子有底色，点哪天就看哪天的小票。"""
    ss = st.session_state
    ss.setdefault("cal_sel", str(today))
    ss.setdefault("cal_month", str(today)[:7])
    ym = ss["cal_month"]
    y, m = int(ym[:4]), int(ym[5:])
    marked = {o["date"] for o in data["orders"]} | {b["date"] for b in data["bills"]}
    css = [f".st-key-cal_{k} button {{ background: rgba(111,120,184,.30) !important; font-weight: 700; }}"
           for k in marked if k.startswith(ym)]
    tot = {}
    for o in data["orders"]:
        if o["date"].startswith(ym):
            tot[o["date"]] = tot.get(o["date"], 0) + sum(i["amount"] - (i.get("refund") or 0) for i in o["items"]) + sum(e["amount"] for e in o.get("extras", []))
    for k, v in tot.items():
        amt = f"{v / 10000:.1f}万" if abs(v) >= 10000 else f"{v:.0f}"
        css.append(f'.st-key-cal_{k} button::after {{ content: "{amt}"; font-size: .66rem; line-height: 1; margin-top: 3px; font-weight: 500; opacity: .8; }}')
    css.append(f".st-key-cal_{today} button {{ box-shadow: inset 0 0 0 1.5px #6F78B8; }}")
    css.append(f".st-key-cal_{ss['cal_sel']} button {{ background: #6F78B8 !important; }} "
               f".st-key-cal_{ss['cal_sel']} button p {{ color: #fff !important; }} "
               f".st-key-cal_{ss['cal_sel']} button::after {{ color: #fff; opacity: .9; }}")
    st.markdown("<style>" + "".join(css) + "</style>", unsafe_allow_html=True)
    st.markdown("日期", help="有底色的日子记过账，日期下面的数字是当天总支出；深色是当前查看的日子，带框的是今天")
    with st.container(key="cal"):
        h1, h2, h3 = st.columns(3)
        if h1.button("‹", key="cal_prev", width="stretch"):
            ss["cal_month"] = an.ym_add(ym, -1)
            st.rerun()
        h2.markdown(f"<div class='cal-title'>{y} 年 {m} 月</div>", unsafe_allow_html=True)
        if h3.button("›", key="cal_next", width="stretch"):
            ss["cal_month"] = an.ym_add(ym, 1)
            st.rerun()
        for c, w in zip(st.columns(7), "一二三四五六日"):
            c.markdown(f"<div class='cal-wk'>{w}</div>", unsafe_allow_html=True)
        for week in calendar.monthcalendar(y, m):
            for c, dd in zip(st.columns(7), week):
                if dd and c.button(str(dd), key=f"cal_{y:04d}-{m:02d}-{dd:02d}", width="stretch"):
                    ss["cal_sel"] = f"{y:04d}-{m:02d}-{dd:02d}"
                    st.rerun()
    if st.button("回到今天", width="stretch", key="cal_today"):
        ss["cal_sel"], ss["cal_month"] = str(today), str(today)[:7]
        st.rerun()
    return dt.date.fromisoformat(ss["cal_sel"])


KINDS = ["周", "月", "季度", "半年", "年", "自定义"]


def span_of(kind, a):
    y, m = a.year, a.month
    if kind == "周":
        s = a - dt.timedelta(days=a.weekday())
        return s, s + dt.timedelta(days=6)
    if kind == "月":
        return dt.date(y, m, 1), month_end(y, m)
    if kind == "季度":
        q = (m - 1) // 3
        return dt.date(y, q * 3 + 1, 1), month_end(y, q * 3 + 3)
    if kind == "半年":
        h = (m - 1) // 6
        return dt.date(y, h * 6 + 1, 1), month_end(y, h * 6 + 6)
    return dt.date(y, 1, 1), dt.date(y, 12, 31)


def span_label(kind, s, e):
    if kind == "周":
        return f"{s:%Y-%m-%d} ~ {e:%m-%d}"
    if kind == "月":
        return f"{s.year}年{s.month}月"
    if kind == "季度":
        return f"{s.year}年第{(s.month - 1) // 3 + 1}季度"
    if kind == "半年":
        return f"{s.year}年{'上' if s.month == 1 else '下'}半年"
    return f"{s.year}年"


def period_calendar(kind, first):
    """用日历选时间段：周、自定义点日期；月、季度、半年、年点月份。选中的范围有深色底，记过账的日子加粗划线。"""
    ss = st.session_state
    ss.setdefault("rp_anchor", str(today))
    ss.setdefault("rg_month", str(today)[:7])
    anchor = dt.date.fromisoformat(ss["rp_anchor"])
    marked = {o["date"] for o in data["orders"]} | {b["date"] for b in data["bills"]}
    SEL = ".st-key-{k} button {{ background: #6F78B8 !important; }} .st-key-{k} button p {{ color: #fff !important; }}"
    TINT = ".st-key-{k} button {{ background: rgba(111,120,184,.28) !important; }}"
    REC = ".st-key-{k} button p {{ font-weight: 700; text-decoration: underline; text-underline-offset: 4px; }}"
    css = []
    custom = kind == "自定义"
    if custom:
        ra, rb = ss.get("rg_a"), ss.get("rg_b")
        s = dt.date.fromisoformat(ra) if ra else None
        e = dt.date.fromisoformat(rb) if rb else s
        label = "先点开始日期" if not s else (f"{s}" if s == e else (f"{s:%m-%d} ~ {e:%m-%d}" if s.year == e.year else f"{s} ~ {e}"))
        ym = ss["rg_month"]
    else:
        s, e = span_of(kind, anchor)
        label = span_label(kind, s, e)
        ym = str(anchor)[:7]
    y, m = int(ym[:4]), int(ym[5:])
    matrix = kind in ("月", "季度", "半年", "年")
    if matrix:
        for mo in range(1, 13):
            key, ms = f"rp_m_{y}-{mo:02d}", dt.date(y, mo, 1)
            if s <= month_end(y, mo) and ms <= e:
                css.append(SEL.format(k=key))
            if any(x.startswith(f"{y}-{mo:02d}") for x in marked):
                css.append(REC.format(k=key))
    else:
        for dd in range(1, calendar.monthrange(y, m)[1] + 1):
            iso = f"{y}-{m:02d}-{dd:02d}"
            d_ = dt.date(y, m, dd)
            key = f"rp_d_{iso}"
            if s and s <= d_ <= e:
                css.append(SEL.format(k=key) if (not custom or d_ in (s, e)) else TINT.format(k=key))
            if iso in marked:
                css.append(REC.format(k=key))
            if d_ == today:
                css.append(f".st-key-{key} button {{ box-shadow: inset 0 0 0 1.5px #6F78B8; }}")
    st.markdown("<style>" + "".join(css) + "</style>", unsafe_allow_html=True)
    if custom:
        st.markdown("起止日期", help="先点开始日期，再点结束日期；想重选，再点一次开始日期。有下划线的日子记过账。")
    with st.container(key="rpcal"):
        n1, n2, n3 = st.columns(3)
        at_end = (not custom) and e >= today
        at_start = (not custom) and s <= first
        if n1.button("‹", key="rp_prev", width="stretch", disabled=at_start):
            if custom:
                ss["rg_month"] = an.ym_add(ym, -1)
            else:
                ss["rp_anchor"] = str(shift_anchor(kind, anchor, -1))
            st.rerun()
        n2.markdown(f"<div class='cal-title'>{label}</div>", unsafe_allow_html=True)
        if n3.button("›", key="rp_next", width="stretch", disabled=at_end):
            if custom:
                ss["rg_month"] = an.ym_add(ym, 1)
            else:
                ss["rp_anchor"] = str(shift_anchor(kind, anchor, 1))
            st.rerun()
        if matrix:
            st.markdown(f"<div class='cal-wk'>{y} 年</div>", unsafe_allow_html=True)
            for r in range(4):
                for c, mo in zip(st.columns(3), range(r * 3 + 1, r * 3 + 4)):
                    if c.button(f"{mo}月", key=f"rp_m_{y}-{mo:02d}", width="stretch"):
                        ss["rp_anchor"] = f"{y}-{mo:02d}-01"
                        st.rerun()
        else:
            for c, w in zip(st.columns(7), "一二三四五六日"):
                c.markdown(f"<div class='cal-wk'>{w}</div>", unsafe_allow_html=True)
            for week in calendar.monthcalendar(y, m):
                for c, dd in zip(st.columns(7), week):
                    if dd and c.button(str(dd), key=f"rp_d_{y}-{m:02d}-{dd:02d}", width="stretch"):
                        iso = f"{y}-{m:02d}-{dd:02d}"
                        if custom:
                            a_, b_ = ss.get("rg_a"), ss.get("rg_b")
                            if not a_ or b_:
                                ss["rg_a"], ss["rg_b"] = iso, None
                            elif iso < a_:
                                ss["rg_a"], ss["rg_b"] = iso, a_
                            else:
                                ss["rg_b"] = iso
                        else:
                            ss["rp_anchor"] = iso
                        st.rerun()
    if st.button("回到本期", key="rp_today", width="stretch"):
        ss["rp_anchor"], ss["rg_month"], ss["rg_a"], ss["rg_b"] = str(today), str(today)[:7], None, None
        st.rerun()
    if not s:
        return None
    return label, s, e


def shift_anchor(kind, a, n):
    if kind == "周":
        return a + dt.timedelta(days=7 * n)
    return an.add_months(a.replace(day=1), {"月": 1, "季度": 3, "半年": 6, "年": 12}[kind] * n)


PAL = {"日常消耗": "#6F78B8", "随手消费": "#A5ABD9", "附加费用": "#D8BE8A", "偶发大件": "#D49A9A", "生活成本": "#86BDB1"}


def hbar(df, y, color="#6F78B8"):
    """横向条形图，条后面直接写金额和说明。"""
    mx = float(df["金额"].max()) or 1.0
    ey = {"field": y, "type": "nominal", "sort": "-x", "axis": {"title": None, "labelLimit": 150, "labelFontSize": 13, "domain": False, "ticks": False}}
    ex = {"field": "金额", "type": "quantitative", "axis": None, "scale": {"domain": [0, mx * 1.45]}}
    spec = {"layer": [
        {"mark": {"type": "bar", "cornerRadiusEnd": 5, "color": color, "height": {"band": 0.62}}, "encoding": {"y": ey, "x": ex}},
        {"mark": {"type": "text", "align": "left", "dx": 6, "fontSize": 12}, "encoding": {"y": {"field": y, "type": "nominal", "sort": "-x"}, "x": ex, "text": {"field": "标签"}}}],
        "height": {"step": 32}, "config": {"view": {"stroke": None}}}
    st.vega_lite_chart(df, spec, width="stretch")


def donut(df):
    spec = {"mark": {"type": "arc", "innerRadius": 58, "outerRadius": 100, "padAngle": 0.02},
            "encoding": {"theta": {"field": "金额", "type": "quantitative"},
                         "color": {"field": "说明", "type": "nominal", "sort": None,
                                   "scale": {"domain": list(df["说明"]), "range": list(df["颜色"])},
                                   "legend": {"orient": "right", "title": None, "labelFontSize": 13, "symbolType": "circle", "labelLimit": 220}},
                         "tooltip": [{"field": "项目"}, {"field": "金额", "format": ".2f"}]},
            "height": 220, "config": {"view": {"stroke": None}}}
    st.vega_lite_chart(df, spec, width="stretch")


t_add, t_rc, t_cmp, t_price, t_rep, t_life, t_set = st.tabs(["记账", "小票", "比价", "价格", "报告", "生活", "设置"])

# ---------------- 记账 ----------------
with t_add:
    b1, b2 = st.columns(2)
    if b1.button("＋ 记一件", type="primary", width="stretch"):
        open_one()
    if b2.button("＋ 记多件", width="stretch"):
        open_multi()
    if st.button("＋ 交通", width="stretch"):
        open_plain(dlg_transport)
    drafts = data["drafts"]
    if drafts:
        with st.expander(f"草稿箱（{len(drafts)}）"):
            for dr in sorted(drafts, key=lambda x: x["updated"], reverse=True):
                f = dr["form"]
                if dr["kind"] == "multi":
                    desc = f"记多件 · {f.get('date', '')} · {f.get('store') or '未填店铺'} · 已加 {len(f.get('items', []))} 件"
                else:
                    amt = f"¥{f['amount']:.2f}" if f.get("amount") else "未填金额"
                    desc = f"记一件 · {f.get('date', '')} · {f.get('item') or '未填物品'} · {amt}"
                st.write(desc + f"　（{dr['updated']}）")
                g1, g2 = st.columns(2)
                if g1.button("继续填写", key="drgo_" + dr["id"], width="stretch"):
                    (open_multi if dr["kind"] == "multi" else open_one)(f, dr["id"])
                if g2.button("删除草稿", key="drdel_" + dr["id"], width="stretch"):
                    if write(lambda d, i=dr["id"]: d.__setitem__("drafts", [x for x in d["drafts"] if x["id"] != i]), "del draft"):
                        st.rerun()
    trs = [r for r in recs if r["date"] == str(today)]
    st.caption(f"今天已记 ¥{sum(r['net'] for r in trs):.2f}，共 {len(trs)} 件")
    for r in trs[-6:][::-1]:
        st.write(f"· {lbl(r)}　¥{r['net']:.2f}")

# ---------------- 小票 ----------------
with t_rc:
    rday = calendar_pick()
    rtxt = receipt.render_day(data, str(rday))
    st.markdown(receipt.render_day_html(data, str(rday)), unsafe_allow_html=True)
    with st.expander("文字版（复制 / 下载）"):
        st.code(rtxt, language=None)
        st.download_button("下载 .txt", rtxt, file_name=f"小票-{rday}.txt", width="stretch")
    drs = [r for r in recs if r["date"] == str(rday)]
    with st.expander(f"修改 / 删除当天记录（{len(drs)}）"):
        if not drs:
            st.caption("这一天没有记录。")
        for r in drs:
            a, b = st.columns([5, 1])
            a.write(f"{lbl(r)}　¥{r['net']:.2f}")
            if b.button("改", key="ed_" + r["id"]):
                clear_dlg()
                dlg_edit(r["id"])

# ---------------- 比价 ----------------
with t_cmp:
    st.caption("把同一种东西的几个选项加进来，自动换算成同一单位，选出最划算的。")
    if st.button("＋ 添加选项", type="primary", width="stretch"):
        open_plain(dlg_cmp)
    for i, o in enumerate(st.session_state["cmp_opts"]):
        a, b = st.columns([6, 1])
        a.write(f"{o['brand'] or '（未填品牌）'}　¥{o['price']:g} / {o['qty']:g}{o['unit']}")
        if b.button("✕", key=f"cmpdel{i}"):
            st.session_state["cmp_opts"].pop(i)
            st.rerun()
    if st.session_state["cmp_opts"]:
        rows, err = calc.compare(st.session_state["cmp_opts"])
        if err:
            st.info(err)
        else:
            b0 = rows[0]
            st.success(f"最划算：{b0['brand']}，{b0['up']:.2f} {b0['label']}，比最贵的省 {b0['save_pct']:.0f}%")
            st.dataframe(pd.DataFrame([{"品牌": r["brand"], "单价": f"{r['up']:.2f} {r['label']}",
                                        "比最贵省": f"{r['save_pct']:.0f}%"} for r in rows]),
                         hide_index=True, width="stretch")
        if st.button("清空选项", width="stretch"):
            st.session_state["cmp_opts"] = []
            st.rerun()

# ---------------- 价格 ----------------
with t_price:
    stat = []
    for nm in sorted({r["item"] for r in recs if r["up"] is not None}):
        rs_ = an.item_records(recs, nm, "upp")
        if rs_:
            last_ = max(rs_, key=lambda r: r["date"])
            stat.append({"物品": nm, "次数": len(rs_),
                         "最近": f"{last_['upp']:.2f} {calc.LABEL[last_['dim']]}",
                         "均价": f"{sum(r['upp'] for r in rs_) / len(rs_):.2f} {calc.LABEL[last_['dim']]}"})
    stat.sort(key=lambda x: (-x["次数"], x["物品"]))
    item = None
    if not stat:
        st.info("记账时填了数量和单位，这里才会出现价格记录。")
    else:
        sdf = pd.DataFrame(stat)
        st.caption("按买的次数从多到少排列，点一行看这个物品的价格趋势。")
        ev = st.dataframe(sdf, hide_index=True, width="stretch", on_select="rerun", selection_mode="single-row",
                          key="price_tbl", column_config={
                              "次数": st.column_config.ProgressColumn("次数", min_value=0, max_value=int(sdf["次数"].max()), format="%d", width="small"),
                              "物品": st.column_config.TextColumn("物品", width="small"),
                              "最近": st.column_config.TextColumn("最近单价", width="small"),
                              "均价": st.column_config.TextColumn("平均单价", width="small")})
        sel = ev.selection.rows if ev is not None and hasattr(ev, "selection") else []
        if sel:
            item = sdf.iloc[sel[0]]["物品"]
    if item:
        st.subheader(item)
        basis = st.radio("单价口径", ["实付（含运费分摊）", "商品价"], horizontal=True)
        key = "upp" if basis.startswith("实付") else "up"
        rs = an.item_records(recs, item, key)
        lab = calc.LABEL[rs[0]["dim"]]
        sts = an.price_stats(rs, key)
        m1, m2 = st.columns(2)
        m1.metric("最低价", f"{sts['lo'][key]:.2f}", help=lab)
        m1.caption(f"{sts['lo']['date']} {sts['lo']['brand']} {sts['lo']['store']}")
        m2.metric("最高价", f"{sts['hi'][key]:.2f}", help=lab)
        m2.caption(f"{sts['hi']['date']} {sts['hi']['brand']} {sts['hi']['store']}")
        m3, m4 = st.columns(2)
        m3.metric("平均价", f"{sts['avg']:.2f}", help=lab)
        m4.metric("最近一次", f"{sts['last'][key]:.2f}", help=lab)
        m4.caption(f"{sts['last']['date']} {sts['last']['brand']}")
        st.caption(f"单位：{lab}，共 {sts['n']} 次记录" + ("；记录不足 3 次，波动判断仅供参考" if sts["n"] < 3 else ""))
        cdf = pd.DataFrame({"日期": pd.to_datetime([r["date"] for r in rs]), "单价": [r[key] for r in rs]})
        st.line_chart(cdf.sort_values("日期").set_index("日期"))
        tbl = pd.DataFrame([{"日期": r["date"][5:], "品牌": r["brand"], "店铺": r["store"], "单价": round(r[key], 2),
                             "标记": "▼最低" if r["id"] == sts["lo"]["id"] else ("▲最高" if r["id"] == sts["hi"]["id"] else "")}
                            for r in sorted(rs, key=lambda r: r["date"], reverse=True)])
        st.dataframe(tbl, hide_index=True, width="stretch")
        cur = an.item_setting(data, item)
        STR = ["随便买", "认品牌", "认品类"]
        with st.expander(f"购买策略：{cur['strategy']}"):
            st.caption("随便买：谁便宜买谁，参与跨品牌建议。认品牌 / 认品类：不管价格就要这个，不参与跨品牌建议；认品牌会提示涨价。")
            sv = st.selectbox("策略", STR, index=STR.index(cur["strategy"]), key=f"str_{item}")
            bv = st.text_input("认的品牌或品类（可不填）", value=cur["brand"], key=f"sb_{item}")
            if st.button("保存策略", key=f"ss_{item}"):
                if write(lambda d: d["item_settings"].__setitem__(item, {"strategy": sv, "brand": bv.strip()}), "set strategy"):
                    st.rerun()
        if cur["strategy"] == "认品牌":
            tr = an.loyal_trend(data, recs, item, today)
            if tr:
                msg = f"近 3 个月 {tr['first']:.2f} → {tr['last']:.2f} {calc.LABEL[tr['dim']]}，变化 {tr['pct']:+.0f}%"
                (st.warning if tr["pct"] >= S["alert_pct"] else st.info)(msg)
            else:
                st.caption("近 3 个月这个品牌记录不足 2 次，暂时看不出涨跌。")
        else:
            bt = an.brand_table(rs, key)
            if len(bt) >= 2:
                st.write("各品牌对比（按平均单价从低到高）")
                st.dataframe(pd.DataFrame(bt).round(2), hide_index=True, width="stretch")

# ---------------- 报告（周 / 月 / 季度 / 半年 / 年 / 自定义） ----------------
with t_rep:
    ds = [o["date"] for o in data["orders"]] + [b["date"] for b in data["bills"]] + [x["date"] for x in data["income"]]
    first = min(dt.date.fromisoformat(x) for x in ds) if ds else today
    kind = st.radio("时间段", KINDS, index=1, horizontal=True, label_visibility="collapsed", key="rep_kind")
    pick_ = period_calendar(kind, first)
    mode_lab = st.radio("口径", ["摊销（默认）", "现金"], horizontal=True,
                        help="摊销：房租按天分摊、水电气用月均；现金：缴费当天算当天支出")
    if pick_:
        label, start, end = pick_
        mode = "cash" if mode_lab == "现金" else "amort"
        rep = an.period_report(data, start, end, mode, today, title=label)
        a, b = st.columns(2)
        a.metric("收入", f"{rep['income']:.2f}")
        b.metric("总支出", f"{rep['spend']:.2f}")
        a.metric("结余", f"{rep['balance']:.2f}")
        b.metric("日均消费", f"{rep['day_avg']:.2f}", help="日常消耗 + 随手消费 + 附加费用，不含偶发大件和生活成本")
        comp = [(k, v) for k, v in (("日常消耗", rep["daily"]), ("随手消费", rep["casual"]), ("附加费用", rep["extras"]),
                                    ("偶发大件", rep["big"]), ("生活成本", rep["living"])) if v > 0.005]
        if comp:
            tot = sum(v for _, v in comp)
            st.markdown("##### 钱花在哪了")
            donut(pd.DataFrame([{"项目": k, "金额": v, "颜色": PAL[k], "说明": f"{k}  ¥{v:.0f}（{v / tot * 100:.0f}%）"} for k, v in comp]))
        tdf = pd.DataFrame(an.trend(data, rep, mode, today))
        if len(tdf) > 1:
            st.markdown("##### 消费走势（按天）" if rep["total_days"] <= 31 else "##### 消费走势（按月）")
            st.bar_chart(tdf.set_index("期间"), color=[PAL[c] for c in tdf.columns[1:]])
        if rep["cats"]:
            st.markdown("##### 日常和随手消费，花在哪类")
            hbar(pd.DataFrame([{"分类": k, "金额": v, "标签": f"¥{v:.0f} · {v / rep['run'] * 100:.0f}%" if rep["run"] else f"¥{v:.0f}"}
                               for k, v in rep["cats"].items() if v > 0]), "分类", PAL["日常消耗"])
        if rep["transport"]:
            st.markdown(f"##### 交通（共 ¥{sum(x['amount'] for x in rep['transport']):.0f}）")
            hbar(pd.DataFrame([{"交通工具": x["item"], "金额": x["amount"], "标签": f"¥{x['amount']:.0f} · {x['n']}次"} for x in rep["transport"]]),
                 "交通工具", PAL["随手消费"])
        if rep["living_rows"]:
            st.markdown("##### 生活成本")
            lv = {}
            for n_, v, nt in rep["living_rows"]:
                if v > 0:
                    cur_ = lv.setdefault(n_, [0.0, nt.split("（")[0]])
                    cur_[0] += v
            hbar(pd.DataFrame([{"名称": n_, "金额": v, "标签": f"¥{v:.0f} · {nt}"} for n_, (v, nt) in lv.items()]), "名称", PAL["生活成本"])
        if rep["bigs"]:
            st.markdown("##### 偶发大件")
            hbar(pd.DataFrame([{"物品": f"{r['date'][5:]} {r['item']}", "金额": r["net"], "标签": f"¥{r['net']:.0f}"} for r in rep["bigs"]]),
                 "物品", PAL["偶发大件"])
        st.markdown("##### 建议")
        if rep["advice"]:
            for t in rep["advice"]:
                st.markdown(f"- {t}")
        else:
            st.caption("暂时没有需要提醒的，数据多了会更准。")
        mtxt = receipt.render_month(rep)
        with st.expander("小票（可复制）"):
            st.code(mtxt, language=None)
            st.download_button("下载 .txt", mtxt, file_name=f"报告-{label.split('（')[0]}.txt", key="mdl")

# ---------------- 生活 ----------------
with t_life:
    l1, l2 = st.columns(2)
    if l1.button("＋ 记缴费", type="primary", width="stretch"):
        open_plain(dlg_bill)
    if l2.button("＋ 记收入", width="stretch"):
        open_plain(dlg_income)
    for t in an.bill_status(data, today):
        st.info(t)
    st.write("缴费记录")
    bl = sorted(data["bills"], key=lambda b: b["date"], reverse=True)
    if not bl:
        st.caption("还没有缴费记录。")
    for b in bl[:20]:
        a, c = st.columns([5, 1])
        a.write(f"{b['date']}　{b['name']}　¥{b['amount']:.2f}")
        if c.button("删", key="bd_" + b["id"]):
            open_plain(dlg_confirm, "bills", b["id"], f"{b['date']} {b['name']} ¥{b['amount']:.2f}")
    if len(bl) > 20:
        st.caption(f"只显示最近 20 条，共 {len(bl)} 条。")
    st.divider()
    st.write("收入记录")
    il = sorted(data["income"], key=lambda x: x["date"], reverse=True)
    if not il:
        st.caption("还没有收入记录。")
    for x in il[:20]:
        a, c = st.columns([5, 1])
        a.write(f"{x['date']}　{x['source']}　¥{x['amount']:.2f}")
        if c.button("删", key="id_" + x["id"]):
            open_plain(dlg_confirm, "income", x["id"], f"{x['date']} {x['source']} ¥{x['amount']:.2f}")

    st.divider()
    st.write("用量追踪")
    if st.button("＋ 新增追踪", width="stretch", key="trk_add"):
        open_plain(dlg_track_add)
    for t in an.tracker_notes(data, today):
        st.info(t)
    trows = an.tracker_rows(data, today)
    qty_txt = lambda r: f"{r['qty']:g}{r['unit']}" if r.get("qty") else ""
    act = [r for r in trows if not r["done"]]
    fin = sorted([r for r in trows if r["done"]], key=lambda r: r["end"], reverse=True)
    if not trows:
        st.caption("自己填一个正在用的东西，用完时点「已用完」，就能知道每一包用了多久，下次快用完时会提醒你备货。")
    for r in act:
        exp, basis = an.tracker_expect(trows, r)
        extra = ""
        if exp:
            left = round(exp - r["days"])
            extra = f"（以往{basis}约 {exp:.0f} 天，" + (f"预计还能用 {left} 天）" if left > 0 else "按以往应该快用完了）")
        st.markdown(f"**{r['item']}{'·' + r['brand'] if r['brand'] else ''}** {qty_txt(r)}　开始 {r['start']}　已用 {r['days']} 天" + extra)
        c1, c2 = st.columns(2)
        if c1.button("已用完", key="trk_done_" + r["id"], width="stretch"):
            open_plain(dlg_track_done, r["id"])
        if c2.button("删除追踪", key="trk_del_" + r["id"], width="stretch"):
            open_plain(dlg_confirm, "trackers", r["id"], f"追踪「{r['item']}」")
    if fin:
        st.write("已用完")
    for r in fin[:10]:
        st.markdown(f"{r['item']}{'·' + r['brand'] if r['brand'] else ''} {qty_txt(r)}：{r['start']} → {r['end']}，"
                    f"用了 **{r['days']} 天**" + (f"，日均 ¥{r['cost_day']:.2f}" if r["cost_day"] else ""))
        c1, c2 = st.columns(2)
        if c1.button("改日期", key="trk_edit_" + r["id"], width="stretch"):
            open_plain(dlg_track_done, r["id"])
        if c2.button("删除", key="trk_rm_" + r["id"], width="stretch"):
            open_plain(dlg_confirm, "trackers", r["id"], f"追踪「{r['item']}」")

# ---------------- 设置 ----------------
with t_set:
    fk = st.selectbox("字体", list(FONTS), index=list(FONTS).index(S.get("font", "B")),
                      format_func=lambda k: FONTS[k][0])
    s1, s2 = st.columns(2)
    bud = s1.number_input("月预算（元，0 为不设）", min_value=0.0, value=float(data["budget"].get("monthly") or 0), step=100.0)
    thr = s2.number_input("单笔超过多少算大件（仅「穿」「其他」）", min_value=0.0, value=float(S["big_threshold"]), step=50.0)
    al = s1.number_input("涨价提醒阈值（%）", min_value=1.0, value=float(S["alert_pct"]), step=1.0)
    TZS = ["Asia/Shanghai", "Asia/Hong_Kong", "Asia/Tokyo", "America/Los_Angeles", "America/New_York", "Europe/London", "UTC"]
    tz = s2.selectbox("时区", TZS, index=TZS.index(S["tz"]) if S["tz"] in TZS else 0)
    st.write("分类设置（建议在电脑上改）")
    cdf = pd.DataFrame([{"分类": k, "性质": KIND_LABEL[v.get("kind", "casual")], "超阈值转大件": bool(v.get("thr"))}
                        for k, v in data["categories"].items()])
    ced = st.data_editor(cdf, num_rows="dynamic", hide_index=True, width="stretch", key="cats",
                         column_config={"性质": st.column_config.SelectboxColumn(options=list(KIND_KEY), required=True)})
    st.write("生活费用类型")
    st.caption("摊销：房租物业这类，付一次覆盖一段时间；按缴费计入：水电气，缴费当月算，另给月均参考。没列出的名称默认按缴费计入。")
    names_b = sorted(set(data["bill_types"]) | {b["name"] for b in data["bills"]})
    bdf = pd.DataFrame([{"名称": nm, "类型": BILL_LABEL[an.bill_kind(data, nm)]} for nm in names_b])
    bed = st.data_editor(bdf, hide_index=True, width="stretch", key="btypes", disabled=["名称"],
                         column_config={"类型": st.column_config.SelectboxColumn(options=list(BILL_KEY), required=True)})
    with st.expander("下拉选项管理"):
        st.caption("选中的选项会从下拉里去掉，已有的记录不受影响。想恢复，取消选中再保存；以后再记一次同名的，也会自动回来。")
        pool = option_pool(data)
        hid_now = data.get("hidden", {})
        HG = [("stores", "店铺"), ("items", "物品"), ("brands", "品牌"), ("tools", "交通工具"),
              ("bills", "缴费名称"), ("income", "收入来源")]
        newh = {}
        for g, nm in HG:
            newh[g] = st.multiselect(f"不要出现的{nm}", pool[g], default=[x for x in hid_now.get(g, []) if x in pool[g]], key=f"hid_{g}")
    if st.button("保存设置", type="primary", width="stretch"):
        newc = {}
        for r in ced.to_dict("records"):
            nm = txt(r["分类"])
            if nm:
                newc[nm] = {"kind": KIND_KEY[r["性质"] or "随手消费"], **({"thr": True} if r["超阈值转大件"] else {})}
        newb = {r["名称"]: BILL_KEY[r["类型"]] for r in bed.to_dict("records")}

        def mut(d):
            d["settings"].update(font=fk, big_threshold=thr, alert_pct=al, tz=tz)
            d["budget"]["monthly"] = bud
            if newc:
                d["categories"] = newc
            d["bill_types"].update(newb)
            d["hidden"] = {g: v for g, v in newh.items() if v}

        if write(mut, "settings"):
            st.session_state["flash"] = "设置已保存"
            st.rerun()
    st.divider()
    r1, r2 = st.columns(2)
    if r1.button("重新同步数据", width="stretch"):
        st.session_state.pop("data", None)
        st.rerun()
    r2.download_button("备份 JSON", json.dumps(data, ensure_ascii=False, indent=1),
                       file_name="expenses-backup.json", width="stretch")
    st.caption("数据存放位置：" + ("GitHub 私有仓库" if storage.github_conf() else "本地测试文件（还没连接 GitHub）"))
