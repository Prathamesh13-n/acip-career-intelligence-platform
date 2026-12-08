import html
import re
import time
from threading import Lock
from urllib.parse import urlparse

from ..ai import ROLES
from .github import request_json

_lock = Lock()
_cache = (0, [])


def load_listings():
    global _cache
    with _lock:
        now = time.monotonic()
        fetched, listings = _cache
        if fetched and now - fetched < 3600:
            return listings, False
        try:
            raw = request_json("https://remotive.com/api/remote-jobs?limit=150", {
                "Accept": "application/json", "User-Agent": "ACIP-Job-Discovery",
            })["jobs"]
            listings = [record for job in raw if (record := normalize(job))]
        except (OSError, ValueError, KeyError, TypeError) as error:
            if fetched:
                return listings, True
            raise RuntimeError("Remotive is temporarily unavailable. Try again shortly.") from error
        _cache = (now, listings)
        return listings, False


def normalize(job):
    url = job.get("url", "")
    if not isinstance(url, str) or len(url) > 500 or urlparse(url).netloc != "remotive.com" or not url.startswith("https://"):
        return None
    if not job.get("id") or not job.get("title") or not job.get("company_name"):
        return None
    description = html.unescape(re.sub(r"<[^>]+>", " ", str(job.get("description", ""))))
    return {
        "id": "remotive:" + str(job["id"]),
        "role": html.unescape(str(job["title"]))[:120],
        "company": html.unescape(str(job["company_name"]))[:120],
        "location": html.unescape(str(job.get("candidate_required_location", "")))[:130],
        "category": str(job.get("category", ""))[:80],
        "published": str(job.get("publication_date", ""))[:40],
        "source": "Remotive",
        "url": url,
        "terms": " ".join([str(job.get("tags", [])), description[:16000]]),
    }


def matching_skills(text, candidate_skills):
    return [skill for skill in candidate_skills if
            re.search(r"(?<![\w+#./-])" + re.escape(skill) +
                      r"(?![\w+#./-])", text, re.I)]


def search(query="", location="", role="", skills=()):
    listings, stale = load_listings()
    keywords = query.lower().split()
    result = []
    sources = set(skills) | set(ROLES.get(role, []))
    for listing in listings:
        title = " ".join([listing["role"], listing["company"], listing["category"]]).lower()
        terms = listing["terms"]
        if not all(word in title or word in terms.lower() for word in keywords):
            continue
        if location and location.lower() not in listing["location"].lower():
            continue
        matched = matching_skills(title + " " + terms, sorted(sources))
        role_match = sum(1 for word in role.lower().split() if word in title)
        weight = len(matched) + 2 * role_match + sum(word in title for word in keywords)
        if role and not keywords and not weight:
            continue
        result.append((weight, {**{key: value for key, value in listing.items() if key != "terms"},
                               "matches": [skill for skill in matched if skill in skills]}))
    result.sort(key=lambda pair: (pair[0], pair[1]["published"]), reverse=True)
    return {"jobs": [entry for _, entry in result[:35]], "stale": stale}


COMPANIES = {
    "amazon": {
        "name": "Amazon",
        "url": "https://atoz.amazon/en-us/jobs/hiring-process",
        "summary": "Amazon describes role-dependent hiring stages and provides resources for several software engineering interview tracks.",
        "practice": "Prepare a structured example of a trade-off you owned and how you measured its outcome.",
    },
    "microsoft": {
        "name": "Microsoft",
        "url": "https://careers.microsoft.com/v2/global/en/hiring-tips",
        "summary": "Microsoft describes structured, role-based interviews that consider skills, learning and collaboration.",
        "practice": "Describe how you learned a new tool quickly and helped your team use it.",
    },
    "google": {
        "name": "Google",
        "url": "https://www.google.com/about/careers/applications/how-we-hire/",
        "summary": "Google Careers publishes information about the hiring process and links to interview preparation resources.",
        "practice": "Explain how you would clarify a problem, compare two solutions and test the one you selected.",
    },
}
