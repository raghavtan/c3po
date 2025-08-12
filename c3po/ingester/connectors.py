import base64
import time
from datetime import datetime, timezone

import requests

from config.constants import Config


# Each connector yields (doc_id, text, metadata_dict)
# They accept a since datetime to fetch only updated content.

def fetch_confluence_pages(since: datetime):
    # expects CONFLUENCE_BASE and CONFLUENCE_API_TOKEN basic auth (user:token)
    base = Config.CONFLUENCE_BASE
    token = Config.CONFLUENCE_API_TOKEN
    user = Config.CONFLUENCE_USER
    if not base or not token:
        return
    headers = {"Accept": "application/json"}
    auth = (user, token)
    start = 0
    limit = 50
    iso_since = since.astimezone(timezone.utc).isoformat()
    # Query by CQL: lastmodified >= "2025-01-01"
    while True:
        q = f"{base}/rest/api/content/search?cql=lastmodified>=\"{iso_since}\"&start={start}&limit={limit}&expand=body.storage,version,space"
        r = requests.get(q, auth=auth, headers=headers)
        r.raise_for_status()
        data = r.json()
        results = data.get("results", [])
        if not results:
            break
        for p in results:
            doc_id = p["id"]
            title = p.get("title")
            body = p.get("body", {}).get("storage", {}).get("value", "")
            # Confluence body is HTML — strip tags naively or keep as is. We'll include raw HTML.
            meta = {"title": title, "url": f"{base}/pages/{doc_id}", "space": p.get("space", {}).get("key")}
            yield doc_id, body, meta
        start += len(results)
        if start >= data.get("size", 0):
            break
        time.sleep(0.5)


def fetch_github_markdown(since: datetime):
    # expects GITHUB_TOKEN. Can specify either comma-separated GITHUB_ORGS or GITHUB_REPOS.
    token = Config.GITHUB_TOKEN
    orgs = Config.GITHUB_ORGS
    repos_str = Config.GITHUB_REPOS
    if not token:
        return
    headers = {"Authorization": f"token {token}", "Accept": "application/vnd.github.v3+json"}
    repos = [r.strip() for r in repos_str.split(",") if r.strip()]
    if orgs:
        for org in [o.strip() for o in orgs.split(",") if o.strip()]:
            page = 1
            while True:
                url = f"https://api.github.com/orgs/{org}/repos?page={page}&per_page=100"
                r = requests.get(url, headers=headers)
                r.raise_for_status()
                data = r.json()
                if not data:
                    break
                repos.extend([item["full_name"] for item in data])
                page += 1
    if not repos:
        return

    iso_since = since.isoformat()
    for repo in repos:
        owner, name = repo.split("/")
        # get file tree recursively
        tree_url = f"https://api.github.com/repos/{owner}/{name}/git/trees/HEAD?recursive=1"
        try:
            tr = requests.get(tree_url, headers=headers)
            tr.raise_for_status()
            tree = tr.json().get("tree", [])
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 409:  # empty repo
                continue
            raise
        for item in tree:
            path = item.get("path", "")
            if not path.lower().endswith(".md"):
                continue
            # fetch blob
            blob_url = f"https://api.github.com/repos/{owner}/{name}/contents/{path}"
            br = requests.get(blob_url, headers=headers)
            br.raise_for_status()
            blob = br.json()
            # check last modified via commits API (best-effort)
            commits_url = f"https.api.github.com/repos/{owner}/{name}/commits?path={path}&per_page=1"
            cr = requests.get(commits_url, headers=headers)
            cr.raise_for_status()
            commit = cr.json()
            commit_date = commit[0]["commit"]["committer"]["date"] if commit else None
            if commit_date and commit_date < iso_since:
                continue
            content = blob.get("content", "")
            encoding = blob.get("encoding", "base64")
            if encoding == "base64":
                text = base64.b64decode(content).decode("utf-8", errors="ignore")
            else:
                text = content
            doc_id = f"{repo}:{path}"
            meta = {"repo": repo, "path": path, "url": blob.get("html_url")}
            yield doc_id, text, meta
            time.sleep(0.2)


def fetch_stackoverflow_teams(since: datetime):
    # expects STACKOVERFLOW_HOST (e.g., yourteam.stackoverflow.com/api)
    # and STACKOVERFLOW_KEY / TOKEN. Use /questions endpoint with 'fromdate' param (unix epoch)
    host = Config.STACKOVERFLOW_API_BASE
    key = Config.STACKOVERFLOW_KEY
    token = Config.STACKOVERFLOW_TOKEN
    if not host:
        return
    page = 1
    pagesize = 50
    fromdate = int(since.timestamp())
    while True:
        url = f"{host}/2.3/questions?page={page}&pagesize={pagesize}&fromdate={fromdate}&order=desc&sort=creation&site=stackoverflow&filter=withbody"
        if key:
            url += f"&key={key}"
        if token:
            url += f"&access_token={token}"
        r = requests.get(url)
        r.raise_for_status()
        data = r.json()
        items = data.get("items", [])
        for it in items:
            qid = it["question_id"]
            title = it.get("title")
            body = it.get("body", "")
            doc_id = f"so:{qid}"
            meta = {"title": title, "link": it.get("link")}
            yield doc_id, body, meta
        if not data.get("has_more"):
            break
        page += 1
        time.sleep(0.5)


def fetch_slack_history(since: datetime):
    # expects SLACK_TOKEN

    token = Config.SLACK_BOT_TOKEN
    if not token:
        return
    headers = {"Authorization": f"Bearer {token}"}

    # Fetch all public channels
    channels = []
    cursor = None
    while True:
        url = "https://slack.com/api/conversations.list"
        params = {"limit": 200, "exclude_archived": True, "types": "public_channel"}
        if cursor:
            params["cursor"] = cursor
        r = requests.get(url, headers=headers, params=params)
        r.raise_for_status()
        data = r.json()
        channels.extend([c["id"] for c in data.get("channels", [])])
        cursor = data.get("response_metadata", {}).get("next_cursor")
        if not cursor:
            break

    oldest = str(int(since.timestamp()))
    for ch in channels:
        cursor = None
        while True:
            url = "https://slack.com/api/conversations.history"
            params = {"channel": ch, "oldest": oldest, "limit": 200}
            if cursor:
                params["cursor"] = cursor
            r = requests.get(url, headers=headers, params=params)
            r.raise_for_status()
            data = r.json()
            for m in data.get("messages", []):
                # include only user messages and thread roots; include text and attachments if present
                text = m.get("text", "")
                user = m.get("user", "")
                ts = m.get("ts")
                doc_id = f"slack:{ch}:{ts}"
                meta = {"channel": ch, "user": user, "ts": ts}
                yield doc_id, text, meta
            cursor = data.get("response_metadata", {}).get("next_cursor")
            if not cursor:
                break
            time.sleep(0.5)
