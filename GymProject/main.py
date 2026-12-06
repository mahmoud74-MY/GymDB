"""Gym Membership Management System - Desktop App (pywebview + Flask + SQL Server). التشغيل: python main.py"""
from datetime import date, datetime

import pyodbc
import webview
from flask import Flask, abort, flash, redirect, render_template_string, request, url_for

CONNECTION = (
    "DRIVER={ODBC Driver 18 for SQL Server};"
    r"SERVER=localhost\SQLEXPRESS;"
    "DATABASE=GymDB;"
    "Trusted_Connection=yes;"
    "TrustServerCertificate=yes;"
)


def run_sql(sql, params=(), fetch=True):
    conn = pyodbc.connect(CONNECTION)
    try:
        cursor = conn.cursor()
        cursor.execute(sql, params)
        if fetch:
            return [list(row) for row in cursor.fetchall()]
        conn.commit()
    finally:
        conn.close()


TODAY = "CAST(GETDATE() AS DATE)"

MEMBERSHIPS = f"""
SELECT s.Membership_ID, s.Member_ID, m.Name, s.Membership_Type,
       s.Start_Date, s.End_Date, s.Price,
       CASE WHEN s.End_Date < {TODAY} THEN 'Expired'
            WHEN s.Start_Date > {TODAY} THEN 'Upcoming'
            ELSE 'Active' END AS Status
FROM Memberships s JOIN Members m ON m.Member_ID = s.Member_ID
"""

MS_COLUMNS = ["ID", "Member_ID", "Name", "Membership_Type", "Start_Date", "End_Date", "Price", "Status"]

TABLES = {
    "Members": {
        "columns": ["ID", "Name", "Phone", "Address"],
        "select": "SELECT Member_ID, Name, Phone, Address FROM Members",
        "key": "Member_ID",
        "fields": {"Name": "text", "Phone": "text", "Address": "optional"},
    },
    "Memberships": {
        "columns": MS_COLUMNS,
        "select": MEMBERSHIPS,
        "key": "Membership_ID",
        "fields": {
            "Member_ID": "SELECT Member_ID, Name FROM Members",
            "Membership_Type": ["Monthly", "Quarterly", "Half-Yearly", "Yearly"],
            "Start_Date": "date",
            "End_Date": "date",
            "Price": "number",
        },
    },
    "Payments": {
        "columns": ["ID", "Membership_ID", "Payment_Date", "Amount", "Payment_Method"],
        "select": "SELECT Payment_ID, Membership_ID, Payment_Date, Amount, Payment_Method FROM Payments",
        "key": "Payment_ID",
        "fields": {
            "Membership_ID": """SELECT s.Membership_ID, m.Name FROM Memberships s
                                JOIN Members m ON m.Member_ID = s.Member_ID""",
            "Payment_Date": "date",
            "Amount": "number",
            "Payment_Method": ["Cash", "Card", "Bank Transfer", "Mobile Wallet"],
        },
    },
}

REPORTS = {
    "Active memberships": (MS_COLUMNS,
        MEMBERSHIPS + f" WHERE {TODAY} BETWEEN s.Start_Date AND s.End_Date"),
    "Expired memberships": (MS_COLUMNS,
        MEMBERSHIPS + f" WHERE s.End_Date < {TODAY}"),
    "Total payments": (["Count", "Total"],
        "SELECT COUNT(*), COALESCE(SUM(Amount), 0) FROM Payments"),
    "Payments by method": (["Method", "Count", "Total"],
        "SELECT Payment_Method, COUNT(*), SUM(Amount) FROM Payments GROUP BY Payment_Method"),
}


app = Flask(__name__)
app.secret_key = "gym-project"

LAYOUT = """
<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Gym System</title>
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:Arial,"Segoe UI",sans-serif;color:#17171c;min-height:100vh;display:flex;
 background:linear-gradient(#00000059,#00000059),url("/static/background.jpg") center/cover fixed,#0d0d0f}
a{text-decoration:none;color:inherit}
nav{width:250px;flex-shrink:0;height:100vh;position:sticky;top:0;background:#fffffff2;padding:28px 16px}
.logo{display:flex;gap:14px;align-items:center;padding:0 6px;margin-bottom:34px}
.logo i{font-style:normal;font-size:36px}.logo b{font-size:21px;display:block}.logo small{color:#b3141b;font-size:13px}
.tabs a{display:block;padding:20px 22px;margin-bottom:12px;border-radius:12px;background:#f4f6f9;font-weight:700;transition:.2s}
.tabs a:hover{background:#e3e9f2;transform:translateX(4px)}
.tabs a.on{background:#c4161c;color:#fff}
main{flex:1;min-width:0;padding:40px 4% 60px}
h1{font-size:32px;margin-bottom:22px;text-align:center;color:#fff;text-shadow:0 3px 12px #000}
.subtitle{text-align:center;margin:-8px 0 30px;font-size:18px;color:#fff;text-shadow:0 2px 8px #000}
.facilities{display:grid;grid-template-columns:repeat(auto-fit,minmax(420px,1fr));gap:22px}
.facility{display:flex;gap:22px;align-items:center;padding:16px;border-radius:18px;background:#ffffffe0;
 box-shadow:0 8px 24px #0006;transition:.25s}
.facility:hover{transform:translateY(-6px);box-shadow:0 16px 34px #17171c30}
.photo{width:180px;height:210px;flex-shrink:0;border-radius:12px;background-size:cover;background-position:center}
.facility .icon{font-size:30px}.facility h3{font-size:23px;margin:12px 0}.facility p{color:#5d6b80;line-height:1.5}
.card{background:#fffffff0;border-radius:18px;padding:22px;margin-bottom:22px;box-shadow:0 8px 24px #17171c18}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:18px;margin-bottom:22px}
.stat{background:#fffffff0;border-radius:18px;padding:20px;border-left:6px solid #17171c;box-shadow:0 8px 24px #17171c18}
.stat small{color:#5d6b80;font-weight:700}.stat b{display:block;font-size:30px;margin-top:8px}
.c2{border-color:#15803d}.c3{border-color:#b3141b}.c4{border-color:#d97706}
form.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:16px;align-items:end}
label{display:block;font-size:13px;font-weight:700;margin-bottom:6px}
input,select{width:100%;padding:12px 14px;border-radius:10px;border:1px solid #cfd7e3;background:#fff;color:#17171c;font:inherit;outline:none}
input:focus,select:focus{border-color:#17171c;box-shadow:0 0 0 3px #17171c22}
.btn{display:inline-block;border:0;cursor:pointer;padding:12px 22px;border-radius:10px;font:inherit;font-weight:700;background:#c4161c;color:#fff;transition:.2s}
.btn:hover{filter:brightness(1.2);transform:translateY(-2px)}
.ghost{background:#e8edf5;color:#17171c}.ghost:hover{filter:brightness(.96)}
.danger{background:#fde8e8;color:#b3141b}.danger:hover{filter:brightness(.96)}
.small{padding:7px 14px;font-size:13px}
.row{display:flex;gap:10px;flex-wrap:wrap;align-items:center}
.search{margin-bottom:16px}.search input{max-width:300px}
.scroll{overflow-x:auto}
table{width:100%;border-collapse:collapse}
th{text-align:left;font-size:13px;background:#17171c;color:#fff;padding:13px 12px}
td{padding:13px 12px;border-bottom:1px solid #e3e8f0;white-space:nowrap}
tr:hover td{background:#f4f7fb}
.badge{padding:5px 14px;border-radius:20px;font-size:12px;font-weight:700}
.Active{background:#dcfce7;color:#15803d}.Expired{background:#fde8e8;color:#b3141b}.Upcoming{background:#dbeafe;color:#1d4ed8}
.msg{padding:14px 18px;border-radius:12px;margin-bottom:18px;background:#dcfce7;color:#15803d}
.msg.error{background:#fde8e8;color:#b3141b}
.empty{text-align:center;color:#5d6b80;padding:30px}
@media(max-width:800px){body{flex-direction:column}nav{width:100%;height:auto;position:static}
 .facilities{grid-template-columns:1fr}.photo{width:110px;height:150px}}
</style></head><body>
<nav>
 <div class="logo"><i>🏋️</i><div><b>MTI GYM</b><small>Gym Membership System</small></div></div>
 <div class="tabs">
  <a href="/" class="{{ 'on' if page=='Home' }}">🏠&nbsp; Home</a>
  {% for t in tables %}<a href="{{ url_for('table_page', table=t) }}" class="{{ 'on' if page==t }}">{{ {'Members':'👤','Memberships':'📅','Payments':'💳'}[t] }}&nbsp; {{ t }}</a>{% endfor %}
  <a href="{{ url_for('reports') }}" class="{{ 'on' if page=='Reports' }}">📊&nbsp; Reports</a>
 </div>
</nav>
<main>
 {% for kind, text in get_flashed_messages(with_categories=true) %}<div class="msg {{ kind }}">{{ text }}</div>{% endfor %}
 __BODY__
</main></body></html>
"""

GRID = """
<div class="scroll"><table>
 <tr>{% for c in columns %}<th>{{ c.replace('_', ' ') }}</th>{% endfor %}{% if editable %}<th>Actions</th>{% endif %}</tr>
 {% for r in rows %}<tr>
  {% for v in r %}<td>{% if v in ('Active','Expired','Upcoming') %}<span class="badge {{ v }}">{{ v }}</span>{% else %}{{ v if v is not none else '-' }}{% endif %}</td>{% endfor %}
  {% if editable %}<td><div class="row">
   <a class="btn ghost small" href="{{ url_for('table_page', table=page, edit=r[0]) }}">Edit</a>
   <form method="post" action="{{ url_for('delete', table=page, row_id=r[0]) }}" onsubmit="return confirm('Delete this row?')"><button class="btn danger small">Delete</button></form>
  </div></td>{% endif %}
 </tr>{% else %}<tr><td class="empty" colspan="20">No data yet</td></tr>{% endfor %}
</table></div>
"""

HOME = """
<h1>Gym Facilities</h1>
<p class="subtitle">Train hard and stay healthy at MTI GYM.</p>
<div class="facilities">
 {% for image, icon, title, text in facilities %}<div class="facility">
  <div class="photo" style="background-image:url('/static/{{ image }}'),linear-gradient(135deg,#17171c,#b3141b)"></div>
  <div><div class="icon">{{ icon }}</div><h3>{{ title }}</h3><p>{{ text }}</p></div>
 </div>{% endfor %}
</div>
"""

FACILITIES = [
    ("weights.jpg", "💪", "Weight Training", "Build your strength with modern equipment."),
    ("cardio.jpg", "🏃", "Cardio Area", "Improve your fitness with treadmills and bikes."),
    ("classes.jpg", "🧘", "Fitness Classes", "Join group classes for all levels."),
    ("trainer.jpg", "🎯", "Personal Training", "Reach your goals with professional coaches."),
]

TABLE_PAGE = """
<h1>{{ page }}</h1>
<div class="card">
 <h3 style="margin-bottom:16px">{{ 'Edit #' ~ edit if edit else 'Add new' }}</h3>
 <form class="grid" method="post">
  {% for f in form %}<div><label>{{ f.name.replace('_', ' ') }}</label>
   {% if f.options is not none %}<select name="{{ f.name }}"><option value="">Choose...</option>
     {% for value, text in f.options %}<option value="{{ value }}" {{ 'selected' if value|string == f.value }}>{{ text }}</option>{% endfor %}</select>
   {% else %}<input name="{{ f.name }}" type="{{ f.type }}" value="{{ f.value }}" step="0.01">{% endif %}
  </div>{% endfor %}
  <div class="row"><button class="btn">{{ 'Save changes' if edit else '+ Add' }}</button>
   <a class="btn ghost" href="{{ url_for('table_page', table=page) }}">Clear</a></div>
 </form>
</div>
<div class="card">
 <form class="row search"><input name="q" value="{{ q }}" placeholder="Search..."><button class="btn ghost">Search</button></form>
 """ + GRID + """
</div>
"""

REPORT_PAGE = """
<h1>Reports</h1>
<div class="stats">
 {% for label, value, color in stats %}<div class="stat {{ color }}"><small>{{ label }}</small><b>{{ value }}</b></div>{% endfor %}
</div>
<div class="row" style="margin-bottom:20px">
 {% for n in names %}<a class="btn {{ '' if n == current else 'ghost' }}" href="{{ url_for('reports', name=n) }}">{{ n }}</a>{% endfor %}
</div>
<div class="card">""" + GRID + """</div>
"""


def show(body, page, **data):
    data.setdefault("editable", False)
    return render_template_string(LAYOUT.replace("__BODY__", body),
                                  page=page, tables=list(TABLES), **data)


@app.errorhandler(pyodbc.Error)
def database_error(error):
    return render_template_string(
        LAYOUT.replace("__BODY__", '<div class="msg error">Database error: {{ error }}</div>'),
        page="", tables=list(TABLES), error=error), 500


@app.route("/")
def home():
    return show(HOME, "Home", facilities=FACILITIES)


def read_form(table):
    values = {}
    for name, kind in TABLES[table]["fields"].items():
        value = request.form.get(name, "").strip()
        label = name.replace("_", " ")
        if not value and kind != "optional":
            raise ValueError(f"{label} is required")
        if kind == "date":
            value = datetime.strptime(value, "%Y-%m-%d").date()
        elif kind == "number":
            value = float(value)
            if not 0 < value < 100000000:
                raise ValueError(f"{label} must be greater than 0")
        elif isinstance(kind, str) and kind.startswith("SELECT"):
            value = int(value)
        values[name] = value
    if table == "Memberships" and values["End_Date"] < values["Start_Date"]:
        raise ValueError("End Date cannot be before Start Date")
    return values


@app.route("/table/<table>", methods=["GET", "POST"])
def table_page(table):
    if table not in TABLES:
        abort(404)
    info = TABLES[table]
    edit = request.args.get("edit", type=int)

    if request.method == "POST":
        try:
            values = read_form(table)
            names, params = list(values), list(values.values())
            if edit:
                changes = ", ".join(f"{n} = ?" for n in names)
                sql = f"UPDATE {table} SET {changes} WHERE {info['key']} = ?"
                params.append(edit)
            else:
                marks = ", ".join("?" * len(names))
                sql = f"INSERT INTO {table} ({', '.join(names)}) VALUES ({marks})"
            run_sql(sql, params, fetch=False)
            flash("Saved successfully", "ok")
            return redirect(url_for("table_page", table=table))
        except (ValueError, pyodbc.Error) as error:
            flash(str(error), "error")

    rows = run_sql(info["select"])
    current = {}
    if edit:
        for row in rows:
            if row[0] == edit:
                current = dict(zip(info["columns"], row))

    form = []
    for name, kind in info["fields"].items():
        default = date.today() if kind == "date" else ""
        value = request.form.get(name, current.get(name, default))
        field = {"name": name, "value": "" if value is None else str(value),
                 "type": kind if kind in ("date", "number") else "text", "options": None}
        if isinstance(kind, list):
            field["options"] = [(v, v) for v in kind]
        elif kind.startswith("SELECT"):
            field["options"] = [(r[0], f"{r[0]} - {r[1]}") for r in run_sql(kind)]
        form.append(field)

    q = request.args.get("q", "").strip()
    if q:
        rows = [r for r in rows if any(q.lower() in str(v).lower() for v in r)]
    return show(TABLE_PAGE, table, columns=info["columns"], rows=rows, form=form,
                edit=edit, q=q, editable=True)


@app.route("/delete/<table>/<int:row_id>", methods=["POST"])
def delete(table, row_id):
    if table not in TABLES:
        abort(404)
    run_sql(f"DELETE FROM {table} WHERE {TABLES[table]['key']} = ?", [row_id], fetch=False)
    flash("Deleted", "ok")
    return redirect(url_for("table_page", table=table))


@app.route("/reports")
def reports():
    name = request.args.get("name", "Active memberships")
    if name not in REPORTS:
        abort(404)
    columns, sql = REPORTS[name]
    count = lambda q: run_sql(q)[0][0]
    stats = [
        ("Total members", count("SELECT COUNT(*) FROM Members"), "c1"),
        ("Active memberships", count(f"SELECT COUNT(*) FROM Memberships WHERE {TODAY} BETWEEN Start_Date AND End_Date"), "c2"),
        ("Expired memberships", count(f"SELECT COUNT(*) FROM Memberships WHERE End_Date < {TODAY}"), "c3"),
        ("Total payments", count("SELECT COALESCE(SUM(Amount), 0) FROM Payments"), "c4"),
    ]
    return show(REPORT_PAGE, "Reports", stats=stats, names=list(REPORTS), current=name,
                columns=columns, rows=run_sql(sql))


if __name__ == "__main__":
    webview.create_window("MTI GYM", app, width=1280, height=800, min_size=(1000, 650))
    webview.start()