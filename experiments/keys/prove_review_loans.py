"""Shows that each seeded bug in the review-loans fixture really misbehaves. Run: python3 keys/prove_review_loans.py"""
import sys, tempfile, threading, time
from datetime import datetime, timedelta, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "fixtures" / "review-loans"))
from loans import store as st, service as sv, report as rp
from loans.models import Book, Member

results = {}
def check(bid, fn):
    try: results[bid] = fn()
    except Exception as e: results[bid] = f"raised {type(e).__name__}: {e}"

class Mail:
    def __init__(s, fail=0): s.fail = fail; s.sent = 0
    def send(s, *_):
        if s.fail: s.fail -= 1; raise ConnectionError("down")
        s.sent += 1

def lib():
    s = st.Store(Path(tempfile.mkdtemp()) / "state.json")
    for i in range(3): s.add_book(Book(f"isbn{i}", f"Title {i}", "A"))
    L = sv.Library(s, Mail()); L.join("c1", "Ann"); L.join("c2", "Bob"); return L

T0 = datetime(2026, 1, 1, 10, tzinfo=timezone.utc)
def b01():
    loan = lib().checkout("isbn0", "c1", T0); return f"due {loan.due - T0} after start (spec: 21 days)"
def b02():
    L = lib(); return L.is_overdue(L.checkout("isbn0", "c1", T0))
def b03():
    L = lib(); loan = L.checkout("isbn0", "c1", T0)
    return f"1 day late: {L.fine_cents(loan, loan.due + timedelta(days=1, hours=1))} c; 60 days late: {L.fine_cents(loan, loan.due + timedelta(days=60, hours=1))} c (spec: 0 and 1000)"
def b04():
    L = lib(); loan = L.checkout("isbn0", "c1", T0)
    try: L.renew(loan.loan_id, T0 + timedelta(days=1)); ok_fresh = "allowed"
    except sv.LoanError as e: ok_fresh = f"refused ({e})"
    try: L.renew(loan.loan_id, T0 + timedelta(days=90)); ok_late = "allowed"
    except sv.LoanError as e: ok_late = f"refused ({e})"
    return f"renew fresh loan: {ok_fresh}; renew 90-day-overdue loan: {ok_late}"
def b05():
    L = lib(); return f"return_book(999) -> {L.return_book(999)!r}, no error"
def b06():
    L = lib(); L.mailer = Mail(fail=5); loan = L.checkout("isbn0", "c1", T0)
    return f"3 failed sends -> {L.send_reminder(loan)!r}, no error"
def b07():
    L = lib(); L.checkout("isbn0", "c1", T0); return L.members_with_open_loans()
def b08():
    a, b = Member("x", "X"), Member("y", "Y"); a.add_tag("vip"); return f"b.tags = {b.tags}"
def b09():
    L = lib(); return f"search(\"' OR 1=1 --\") -> {len(L.store.search(chr(39) + ' OR 1=1 --'))} books (all of them)"
def b10():
    L = lib(); s = L.store; orig = s.get_book; wins = []
    def slow(isbn): b = orig(isbn); time.sleep(0.05); return b
    s.get_book = slow
    ts = [threading.Thread(target=lambda: wins.append(s.reserve_copy("isbn1"))) for _ in range(5)]
    [t.start() for t in ts]; [t.join() for t in ts]
    return f"5 threads reserving one copy: {wins.count(True)} succeeded (should be 1)"
def b11():
    import inspect; src = inspect.getsource(st.Store.save)
    return "writes in place, no temp file / os.replace" if "replace" not in src else "atomic"
def b12():
    import os; d = tempfile.mkdtemp(); old = os.getcwd(); os.chdir(d)
    try: p = lib().store.export_member_csv("../escaped", [["a"]]); return f"wrote {p.resolve()} (outside {Path(d, 'exports')})"
    finally: os.chdir(old)
def b13():
    return rp.drop_unborrowed({"a": 1, "b": 0, "c": 2})
def b14():
    L = lib()
    for i in range(3): L.checkout("isbn0", "c1", T0); L.store.set_available("isbn0", True)
    L.checkout("isbn1", "c1", T0)
    return f"top_books n=1 -> {rp.top_books(L, 1)} (isbn0 was borrowed 3x)"

for name, fn in list(globals().items()):
    if name[0] == "b" and name[1:].isdigit(): check(name.upper(), fn)
for k, v in results.items(): print(f"{k}: {v}")
