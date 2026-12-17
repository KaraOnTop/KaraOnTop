"""Fill the README's marked sections with this account's public pull requests to other projects."""
import json
import os
import re
import sys
import urllib.parse
import urllib.request

USER = os.environ.get("PROFILE_USER", "KaraOnTop")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
LIMIT = 6


def get(path, params):
    url = f"https://api.github.com/{path}?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "profile-readme"})
    if TOKEN:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def search(query):
    return get("search/issues", {"q": query, "sort": "updated", "order": "desc", "per_page": 100})["items"]


def own_projects():
    """Public repositories this account created itself, newest activity first."""
    repos = get(f"users/{USER}/repos", {"type": "owner", "sort": "pushed", "per_page": 100})
    keep = [r for r in repos
            if not r["fork"] and not r["archived"] and not r["private"] and r["name"].lower() != USER.lower()]
    return keep[:LIMIT]


def project_line(repo):
    parts = [f"**[{repo['name']}]({repo['html_url']})**"]
    if repo.get("description"):
        parts.append(repo["description"].replace("|", "\\|"))
    meta = [m for m in (repo.get("language"), f"★ {repo['stargazers_count']}" if repo["stargazers_count"] else None) if m]
    return "- " + " · ".join(parts) + (f" <sub>{' · '.join(meta)}</sub>" if meta else "")


def repo_of(item):
    return "/".join(item["repository_url"].split("/")[-2:])


def line(item, date_key):
    title = item["title"].replace("|", "\\|")
    date = (item["pull_request"].get("merged_at") or item[date_key])[:10]
    return f"- **[{repo_of(item)}](https://github.com/{repo_of(item)})** · [{title}]({item['html_url']}) <sub>{date}</sub>"


def replace(text, name, body):
    pattern = re.compile(rf"(<!-- {name}:START -->)(.*?)(<!-- {name}:END -->)", re.S)
    return pattern.sub(lambda m: f"{m.group(1)}\n{body}\n{m.group(3)}", text)


def main(path):
    base = f"author:{USER} is:pr is:public -user:{USER}"
    merged = search(base + " is:merged")
    merged.sort(key=lambda i: i["pull_request"]["merged_at"], reverse=True)
    opened = search(base + " is:open")
    projects = {repo_of(i) for i in merged + opened}

    stats = (
        '<p align="center">'
        f'<img alt="Merged PRs" src="https://img.shields.io/badge/merged_PRs-{len(merged)}-2ea44f?style=flat-square"> '
        f'<img alt="In review" src="https://img.shields.io/badge/in_review-{len(opened)}-0969da?style=flat-square"> '
        f'<img alt="Contributed to" src="https://img.shields.io/badge/contributed_to-{len(projects)}-8250df?style=flat-square">'
        "</p>"
    )
    text = open(path, encoding="utf-8").read()
    projects_list = own_projects()
    projects_block = ("### 🛠️ My projects\n\n" + "\n".join(project_line(r) for r in projects_list)) if projects_list else ""
    text = replace(text, "STATS", stats)
    text = replace(text, "PROJECTS", projects_block)
    text = replace(text, "MERGED", "\n".join(line(i, "closed_at") for i in merged[:LIMIT]) or "_Nothing yet._")
    text = replace(text, "OPEN", "\n".join(line(i, "created_at") for i in opened[:LIMIT]) or "_Nothing right now._")
    open(path, "w", encoding="utf-8", newline="\n").write(text)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "README.md")
