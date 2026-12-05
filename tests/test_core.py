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


def test_saved_resumes_save_list_load():
    u1, _ = db.signup("u1@test.com", "Passw0rdx")
    rid = db.save_resume(u1, "ML Resume v1", "ML Engineer", "resume text here", 85)
    assert rid is not None
    lst = db.list_saved_resumes(u1)
    assert len(lst) == 1
    assert lst[0]["name"] == "ML Resume v1"
    assert lst[0]["role"] == "ML Engineer"
    assert lst[0]["ats_score"] == 85
    loaded = db.get_saved_resume(u1, rid)
    assert loaded["resume_text"] == "resume text here"


def test_saved_resumes_user_isolation():
    u1, _ = db.signup("u1_iso@test.com", "Passw0rdx")
    u2, _ = db.signup("u2_iso@test.com", "Passw0rdx")
    rid = db.save_resume(u1, "My Resume", "ML Engineer", "secret resume", 90)
    # User 2 should not see user 1's resume
    assert db.get_saved_resume(u2, rid) is None
    assert len(db.list_saved_resumes(u2)) == 0
    # User 2 cannot delete user 1's resume
    db.delete_saved_resume(u2, rid)
    assert db.get_saved_resume(u1, rid) is not None


def test_saved_resumes_rename_delete():
    u1, _ = db.signup("u3@test.com", "Passw0rdx")
    rid = db.save_resume(u1, "Old Name", "SDE", "text", 80)
    db.rename_saved_resume(u1, rid, "New Name")
    loaded = db.get_saved_resume(u1, rid)
    assert loaded["name"] == "New Name"
    db.delete_saved_resume(u1, rid)
    assert db.get_saved_resume(u1, rid) is None
    assert len(db.list_saved_resumes(u1)) == 0
