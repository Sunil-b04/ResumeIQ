import os, tempfile
os.environ["RESUMEIQ_DB"] = os.path.join(tempfile.mkdtemp(), "t.db")
import db
from jd_matcher import match_resume_to_jd


def test_auth_and_lockout():
    uid, err = db.signup("a@b.com", "weak"); assert uid is None
    uid, _ = db.signup("a@b.com", "Passw0rdx"); assert uid
    assert db.signup("a@b.com", "Passw0rdx")[0] is None
    assert db.login("a@b.com", "Passw0rdx")[0] == uid
    for _ in range(5): db.login("a@b.com", "wrong")
    assert db.login("a@b.com", "Passw0rdx")[0] is None


def test_tracker_isolated_per_user():
    u1, _ = db.signup("x@y.com", "Passw0rdx"); u2, _ = db.signup("z@y.com", "Passw0rdx")
    i = db.add_application(u1, "Co", "ML", 80, "jd")
    db.delete_application(u2, i); assert len(db.list_applications(u1)) == 1
    db.update_status(u1, i, "Applied"); assert db.list_applications(u1)[0]["status"] == "Applied"


def test_matcher():
    m = match_resume_to_jd("Python scikit-learn developer", "Need Python and Docker and Kubernetes")
    assert "python" in [s.lower() for s in m["matched"]] and 0 < m["match_pct"] <= 100
