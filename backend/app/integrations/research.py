import re
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import quote

import httpx
from pydantic import BaseModel, Field, HttpUrl


class Result(BaseModel):
    source_type: str
    source_id: str
    title: str = Field(min_length=1)
    url: HttpUrl
    excerpt: str
    details: dict


def normalize(source, item):
    if source == "GitHub":
        name = item["full_name"]
        if item.get("private") or not re.fullmatch(r"[\w.-]+/[\w.-]+", name):
            raise ValueError()
        return Result(source_type=source, source_id="github:" + name.lower(), title=name,
                      url="https://github.com/" + name, excerpt=(item.get("description") or "")[:800],
                      details={"language": item.get("language")})
    doi = item["DOI"].strip().lower()
    if not doi.startswith("10.") or "/" not in doi:
        raise ValueError()
    dates = (item.get("published") or {}).get("date-parts") or [[None]]
    return Result(source_type=source, source_id="doi:" + doi, title=item["title"][0].strip()[:400],
                  url="https://doi.org/" + quote(doi, safe="/"),
                  excerpt=re.sub("<[^>]+>", "", item.get("abstract") or "")[:800],
                  details={"year": dates[0][0]})


def fetch(source, query, page, token):
    headers = {"User-Agent": "ProjectPathAI/0.2"}
    github = source == "GitHub"
    if github:
        url = "https://api.github.com/search/repositories"
        params = {"q": query, "page": page, "per_page": 5}
        if token:
            headers["Authorization"] = "Bearer " + token
    else:
        url = "https://api.crossref.org/works"
        params = {"query.bibliographic": query, "rows": 5, "offset": (page - 1) * 5,
                  "select": "DOI,title,published,abstract"}
    try:
        response = httpx.get(url, params=params, headers=headers, timeout=httpx.Timeout(9, connect=4))
        if response.status_code == 429 or (response.status_code == 403 and
                response.headers.get("x-ratelimit-remaining") == "0"):
            return "quota reached", []
        response.raise_for_status()
        data = response.json()
        items = data["items"] if github else data["message"]["items"]
        if not isinstance(items, list):
            raise ValueError()
        results = {}
        partial = bool(data.get("incomplete_results"))
        for item in items[:5]:
            try:
                result = normalize(source, item)
                results[result.source_id] = result.model_dump(mode="json")
            except (ValueError, KeyError, TypeError, IndexError, AttributeError):
                partial = True
        return ("partial" if partial else "live" if results else "no results"), list(results.values())
    except httpx.TimeoutException:
        return "timed out", []
    except (httpx.HTTPError, KeyError, TypeError, ValueError, AttributeError):
        return "unavailable", []


def search(query, page, token):
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs = {name: pool.submit(fetch, name, query, page, token)
                for name in ("GitHub", "Crossref")}
        statuses, records = {}, []
        for name, job in jobs.items():
            statuses[name], rows = job.result()
            records.extend(rows)
        return statuses, records
