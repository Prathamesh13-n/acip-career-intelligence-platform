import ast
import base64
import json
import os
import re
from pathlib import PurePosixPath
from urllib.error import URLError
from urllib.parse import quote, urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def request_json(url, headers, body=None):
    request = Request(url, headers=headers, data=body)
    with build_opener(NoRedirect()).open(request, timeout=7) as response:
        payload = response.read(2_000_001)
    if len(payload) > 2_000_000:
        raise ValueError("The external service returned a response exceeding the review limit.")
    return json.loads(payload)


def github_json(path, token=None):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "ACIP-Project-Review",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return request_json("https://api.github.com" + path, headers)


def oauth_config():
    return {name: os.getenv("ACIP_GITHUB_" + name.upper(), "") for name in
            ("client_id", "client_secret", "redirect_uri")}


def oauth_identity(config, code, verifier):
    response = request_json("https://github.com/login/oauth/access_token", {
        "Accept": "application/json", "Content-Type": "application/x-www-form-urlencoded",
        "User-Agent": "ACIP",
    }, urlencode({**config, "code": code, "code_verifier": verifier}).encode())
    if not response.get("access_token"):
        raise ValueError("GitHub did not authorize this account connection.")
    user = github_json("/user", response["access_token"])
    return {"login": user["login"], "github_id": str(user["id"])}


def sample_file(path, item):
    sha = item.get("sha", "")
    if not re.fullmatch(r"[a-f0-9]{40}", sha):
        return None
    try:
        data = github_json(f"{path}/git/blobs/{sha}")
        if data.get("encoding") != "base64":
            return None
        return base64.b64decode(data["content"]).decode("utf-8", errors="replace")
    except (URLError, TimeoutError, ValueError, KeyError):
        return None


def inspect_code(filename, text):
    if filename.lower().endswith(".py"):
        try:
            tree = ast.parse(text)
            symbols = [node.name for node in ast.walk(tree) if isinstance(
                node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
            )]
            return {"path": filename, "lines": len(text.splitlines()), "symbols": symbols[:10],
                    "assertions": sum(isinstance(node, ast.Assert) for node in ast.walk(tree))}
        except (SyntaxError, RecursionError):
            pass
    return {"path": filename, "lines": len(text.splitlines()), "symbols": [],
            "assertions": len(re.findall(r"\b(?:assert|expect)\s*\(", text))}


def review_repository(url):
    owner, repository = url.rstrip("/").split("/")[-2:]
    path = "/repos/" + quote(owner, safe="") + "/" + quote(repository, safe="")
    try:
        metadata = github_json(path)
        branch = quote(metadata["default_branch"], safe="")
        tree = github_json(f"{path}/git/trees/{branch}?recursive=1")
    except (URLError, TimeoutError, KeyError) as error:
        raise ValueError("GitHub could not load this public repository. Check the URL or try again later.") from error
    items = {item["path"]: item for item in tree.get("tree", [])
             if item.get("type") == "blob" and item.get("mode") == "100644"}
    files = sorted(items)
    tests = [name for name in files if "tests/" in name.lower() or
             name.rsplit("/", 1)[-1].lower().startswith("test_") or ".test." in name.lower()]
    readme = next((name for name in files if name.lower().startswith("readme") and "/" not in name), None)
    source_extensions = {".py", ".js", ".jsx", ".ts", ".tsx", ".java", ".go", ".rs", ".cs", ".sql"}
    candidates = [name for name in files if 0 < items[name].get("size", 0) <= 30_000
                  and PurePosixPath(name).suffix.lower() in source_extensions
                  and not set(PurePosixPath(name).parts) & {"vendor", "node_modules", "dist"}]
    tests_set = set(tests)
    selected = [name for name in candidates if name not in tests_set][:2] + [
        name for name in candidates if name in tests_set
    ][:1]
    samples = []
    for filename in selected:
        content = sample_file(path, items[filename])
        if content:
            samples.append(inspect_code(filename, content))
    readme_text = sample_file(path, items[readme]) if readme and 0 < items[readme].get("size", 0) <= 30_000 else None
    return {
        "language": metadata.get("language"),
        "readme": readme,
        "readme_sections": re.findall(r"^#{1,6}\s+(.{1,130})$", readme_text or "", re.MULTILINE)[:10],
        "code_samples": samples,
        "tests": tests[:12],
        "test_count": len(tests),
        "truncated": bool(tree.get("truncated")),
        "question": (f"Describe a decision in {samples[0]['path']} and how you would test it." if samples else
                     f"Describe what {tests[0]} checks and what failure it would catch."
                     if tests else "Which project behavior would you test first, and how would you verify it?"),
    }
