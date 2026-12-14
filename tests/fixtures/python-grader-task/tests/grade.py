from pathlib import Path

answer = Path("/app/answer.txt")
ok = answer.is_file() and answer.read_text().strip() == "42"
Path("/logs/verifier/reward.txt").write_text("1\n" if ok else "0\n")
print("pass" if ok else "fail")
