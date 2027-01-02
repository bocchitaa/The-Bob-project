# Looks for keys and private files before anything is shared. Git runs it before each commit, once you have
# typed this in the folder:  git config core.hooksPath .githooks
# It never shows what it found, only where.
import re
import subprocess
import sys

PRIVATE = re.compile(r"(^|/)(data|env|build|dist|models|voice_replies|player_profile\w*)/|(^|/)(settings|history|tasks)\.json$|(^|/)(notes|where|phone|phone-chat|password)\.txt$"
                     r"|\.(wav|mp3|flac|m4a|apk|jks|log|exe|spec|pem|key)$|(^|/)\.env", re.IGNORECASE)
SECRETS = (
    ("an ID or key (32 letters and numbers)", re.compile(rb"(?<![0-9a-f])[0-9a-f]{32}(?![0-9a-f])", re.IGNORECASE)),
    ("a key or password in the code", re.compile(rb"(?:api_?key|\w+_id|secret|password|token)[\"']?\s*[:=]\s*[\"'][^\"'\s]{12,}[\"']", re.IGNORECASE)),
    ("a saved key", re.compile(rb"encrypted:[A-Za-z0-9+/]{20,}")),
    ("an access token", re.compile(rb"\b(?:gh[pousr]_|github_pat_|sk-)[A-Za-z0-9_-]{16,}")),
    ("a private key", re.compile(rb"-----BEGIN [A-Z ]*PRIVATE KEY")),
    ("an email address", re.compile(rb"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.(?:com|net|org|edu|bd)\b")),
    ("a folder with a user name", re.compile(rb"[A-Z]:\\{1,2}Users\\{1,2}(?!you\b)[A-Za-z0-9]", re.IGNORECASE)),
)


def problems(name, content):
    found = ["a private file"] if PRIVATE.search(name) and name != "phone app/assets/tasks.json" else []
    if name == "LICENSE" or name.endswith((".png", ".ico")):
        return found
    return found + [f"{what}, line {number}" for number, line in enumerate(content.splitlines(), 1)
                    for what, pattern in SECRETS if pattern.search(line)]


def git(*words):
    return subprocess.run(["git", *words], capture_output=True, check=True).stdout


def main():
    # Everything that is ready to be committed, exactly as it would be shared
    names = git("ls-files", "-z").decode("utf-8").split("\0")[:-1]
    bad = [(name, problem) for name in names for problem in problems(name, git("show", ":" + name))]
    for name, problem in bad:
        print(f"STOP: {name}: {problem}")
    print("Nothing was committed. Take it out first." if bad else f"No secrets in {len(names)} files.")
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main())
