from flask import Flask, render_template, request, redirect, url_for, flash
from pathlib import Path
from datetime import date, datetime
from collections import defaultdict
import json, uuid

app = Flask(__name__)
app.secret_key = "local-expense-splitter-key"
DATA = Path(__file__).resolve().parent / "data"
GROUPS_FILE, EXPENSES_FILE = DATA / "groups.json", DATA / "expenses.json"

def read_json(path, default):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return default

def save_json(path, data):
    DATA.mkdir(exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)

def load_data():
    return read_json(GROUPS_FILE, []), read_json(EXPENSES_FILE, [])

def seed_sample_data():
    groups, expenses = load_data()
    if not groups:
        groups = [{"id":"college-friends","name":"College Friends",
                   "members":["Rahul","Aman","Priya","Rohan"],"created_at":date.today().isoformat()}]
        save_json(GROUPS_FILE, groups)
    if not expenses:
        for title, amount, payer, category in [
            ("Dinner",1200,"Rahul","Food"), ("Movie",800,"Aman","Entertainment"),
            ("Cab",400,"Priya","Travel"), ("Snacks",300,"Rohan","Food")]:
            expenses.append({"id":str(uuid.uuid4()),"group_id":"college-friends","title":title,
                "amount":amount,"payer":payer,"participants":["Rahul","Aman","Priya","Rohan"],
                "category":category,"expense_date":date.today().isoformat(),
                "created_at":datetime.now().isoformat()})
        save_json(EXPENSES_FILE, expenses)

def group_expenses(group_id, expenses):
    return [e for e in expenses if e["group_id"] == group_id]

def calculate_balances(group, expenses):
    # Positive = should receive; negative = owes.
    balances = {m: 0.0 for m in group["members"]}
    for e in expenses:
        people = e["participants"]
        if not people: continue
        share = float(e["amount"]) / len(people)
        if e["payer"] in balances: balances[e["payer"]] += float(e["amount"])
        for person in people:
            if person in balances: balances[person] -= share
    return {m: round(v, 2) for m, v in balances.items()}

def simplify_settlements(balances):
    debtors = [[n, -v] for n,v in balances.items() if v < -0.005]
    creditors = [[n, v] for n,v in balances.items() if v > 0.005]
    result, i, j = [], 0, 0
    while i < len(debtors) and j < len(creditors):
        amount = round(min(debtors[i][1], creditors[j][1]), 2)
        if amount: result.append({"from":debtors[i][0],"to":creditors[j][0],"amount":amount})
        debtors[i][1] = round(debtors[i][1]-amount, 2)
        creditors[j][1] = round(creditors[j][1]-amount, 2)
        if debtors[i][1] < .01: i += 1
        if creditors[j][1] < .01: j += 1
    return result

@app.template_filter("inr")
def inr(value):
    return "₹{:,.2f}".format(float(value))

@app.route("/")
def index():
    groups, expenses = load_data()
    total = round(sum(float(e["amount"]) for e in expenses if not e.get("is_settlement")),2)
    members = len(set(m for g in groups for m in g["members"]))
    recent = sorted(expenses,key=lambda e:e.get("created_at",""),reverse=True)[:5]
    active = groups[0] if groups else None
    balances = calculate_balances(active,group_expenses(active["id"],expenses)) if active else {}
    return render_template("index.html",groups=groups,total=total,members=members,recent=recent,balances=balances)

@app.route("/groups",methods=["GET","POST"])
def groups_page():
    groups, expenses = load_data()
    if request.method == "POST":
        name=request.form.get("group_name","").strip()
        members=list(dict.fromkeys(x.strip() for x in request.form.get("members","").split(",") if x.strip()))
        if not name or len(members)<2: flash("Enter a group name and at least two members.","error")
        else:
            groups.append({"id":str(uuid.uuid4()),"name":name,"members":members,"created_at":date.today().isoformat()})
            save_json(GROUPS_FILE,groups); flash("Group created successfully.","success")
            return redirect(url_for("groups_page"))
    details=[{"group":g,"total":sum(e["amount"] for e in group_expenses(g["id"],expenses)),"count":len(group_expenses(g["id"],expenses))} for g in groups]
    return render_template("groups.html",details=details)

@app.route("/groups/<group_id>/members",methods=["POST"])
def add_member(group_id):
    groups, _=load_data(); name=request.form.get("member_name","").strip()
    for g in groups:
        if g["id"]==group_id:
            if name and name not in g["members"]:
                g["members"].append(name); save_json(GROUPS_FILE,groups); flash("Member added.","success")
            else: flash("Enter a new member name.","error")
            break
    return redirect(url_for("groups_page"))

@app.route("/add-expense",methods=["GET","POST"])
def add_expense():
    groups, expenses=load_data()
    gid=request.args.get("group_id") or request.form.get("group_id") or (groups[0]["id"] if groups else "")
    active=next((g for g in groups if g["id"]==gid),None)
    if request.method=="POST":
        try: amount=float(request.form.get("amount","0"))
        except ValueError: amount=0
        title=request.form.get("title","").strip(); payer=request.form.get("payer","")
        people=request.form.getlist("participants")
        if not active or not title or amount<=0 or payer not in active["members"] or not people:
            flash("Check title, positive amount, payer and at least one participant.","error")
        elif any(p not in active["members"] for p in people): flash("Invalid participant.","error")
        else:
            expenses.append({"id":str(uuid.uuid4()),"group_id":gid,"title":title,"amount":round(amount,2),
                "payer":payer,"participants":people,"category":request.form.get("category","Other"),
                "expense_date":request.form.get("expense_date") or date.today().isoformat(),
                "created_at":datetime.now().isoformat()})
            save_json(EXPENSES_FILE,expenses); flash("Expense saved. Balances updated.","success")
            return redirect(url_for("transactions_page"))
    return render_template("add_expense.html",groups=groups,active=active,today=date.today().isoformat())

@app.route("/balances")
def balances_page():
    groups, expenses=load_data(); gid=request.args.get("group_id") or (groups[0]["id"] if groups else "")
    active=next((g for g in groups if g["id"]==gid),None)
    balances=calculate_balances(active,group_expenses(gid,expenses)) if active else {}
    return render_template("balances.html",groups=groups,active=active,balances=balances,
                           settlements=simplify_settlements(balances))

@app.route("/settle",methods=["POST"])
def settle():
    groups, expenses=load_data(); gid=request.form.get("group_id")
    payer=request.form.get("payer"); receiver=request.form.get("receiver")
    try: amount=float(request.form.get("amount","0"))
    except ValueError: amount=0
    group=next((g for g in groups if g["id"]==gid),None)
    if group and payer in group["members"] and receiver in group["members"] and payer!=receiver and amount>0:
        expenses.append({"id":str(uuid.uuid4()),"group_id":gid,"title":"Settlement","amount":round(amount,2),
            "payer":payer,"participants":[receiver],"category":"Settlement","expense_date":date.today().isoformat(),
            "created_at":datetime.now().isoformat(),"is_settlement":True})
        save_json(EXPENSES_FILE,expenses); flash("Settlement recorded.","success")
    else: flash("Invalid settlement details.","error")
    return redirect(url_for("balances_page",group_id=gid))

@app.route("/transactions")
def transactions_page():
    groups, expenses=load_data(); gid=request.args.get("group_id","")
    items=[e for e in expenses if not gid or e["group_id"]==gid]
    items.sort(key=lambda e:(e.get("expense_date",""),e.get("created_at","")),reverse=True)
    names={g["id"]:g["name"] for g in groups}
    return render_template("transactions.html",items=items,groups=groups,gid=gid,names=names)

@app.route("/delete/<expense_id>",methods=["POST"])
def delete_expense(expense_id):
    _, expenses=load_data(); updated=[e for e in expenses if e["id"]!=expense_id]
    save_json(EXPENSES_FILE,updated); flash("Transaction deleted; balances recalculate automatically.","success")
    return redirect(url_for("transactions_page"))

@app.route("/reports")
def reports_page():
    groups, expenses=load_data(); gid=request.args.get("group_id") or (groups[0]["id"] if groups else "")
    active=next((g for g in groups if g["id"]==gid),None)
    items=group_expenses(gid,expenses) if active else []
    cats,months,paid=defaultdict(float),defaultdict(float),defaultdict(float)
    for e in items:
        if e.get("is_settlement"): continue
        cats[e.get("category","Other")]+=e["amount"]; months[e["expense_date"][:7]]+=e["amount"]; paid[e["payer"]]+=e["amount"]
    return render_template("reports.html",groups=groups,active=active,total=sum(cats.values()),
        cats=dict(cats),months=dict(sorted(months.items(),reverse=True)),paid=dict(paid))

@app.route("/settings",methods=["GET","POST"])
def settings_page():
    if request.method=="POST":
        save_json(GROUPS_FILE,[]); save_json(EXPENSES_FILE,[]); seed_sample_data()
        flash("Sample data restored.","success"); return redirect(url_for("settings_page"))
    groups,expenses=load_data()
    return render_template("settings.html",group_count=len(groups),expense_count=len(expenses))

if __name__=="__main__":
    DATA.mkdir(exist_ok=True); seed_sample_data(); app.run(debug=True)
