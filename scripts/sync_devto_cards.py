"""Synchronise les 6 derniers articles DEV.to de tayier-ai dans README.md."""
from __future__ import annotations

import html
import json
import re
import urllib.request
from pathlib import Path
from typing import Any, Dict, List

API_URL = "https://dev.to/api/articles?username=tayier-ai&per_page=6"
START_MARKER = "<!-- DEVTO:START -->"
END_MARKER = "<!-- DEVTO:END -->"
README_PATH = Path(__file__).resolve().parents[1] / "README.md"


def fetch_articles() -> List[Dict[str, Any]]:
    """Récupère les 6 derniers articles publics DEV.to avec un User-Agent valide."""
    req = urllib.request.Request(
        API_URL,
        headers={
            "User-Agent": "Mozilla/5.0 (compatible; TayierProfileSync/1.0)",
            "Accept": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return [a for a in data if isinstance(a, dict)][:6]


def render_card(article: Dict[str, Any]) -> str:
    """Construit une cellule HTML <td> pour un article DEV.to."""
    title = html.escape(str(article.get("title") or "Article").strip())
    url = html.escape(str(article.get("url") or "https://dev.to/tayier-ai").strip())
    cover = str(article.get("cover_image") or article.get("social_image") or "").strip()
    pub = html.escape(str(article.get("published_at") or "")[:10])
    tags_raw = article.get("tag_list") or []
    if isinstance(tags_raw, str):
        tags = [t.strip() for t in tags_raw.split(",") if t.strip()]
    else:
        tags = [str(t).strip() for t in tags_raw if str(t).strip()]
    tags_str = html.escape(" · ".join(f"`{t}`" for t in tags[:3]))
    img_block = (
        f'<a href="{url}"><img src="{html.escape(cover)}" alt="{title}" width="100%" /></a><br/>'
        if cover
        else ""
    )
    meta = f"<sub>{pub}</sub>" + (f" &nbsp; {tags_str}" if tags_str else "")
    return (
        f'    <td width="50%" valign="top">\n'
        f"      {img_block}\n"
        f'      <h4><a href="{url}">{title}</a></h4>\n'
        f"      <p>{meta}</p>\n"
        f"    </td>"
    )


def render_grid(articles: List[Dict[str, Any]]) -> str:
    """Assemble la grille HTML 2 colonnes des articles DEV.to."""
    if not articles:
        return "<p>No articles found on DEV.to.</p>"
    rows: List[str] = ["<table>"]
    for idx in range(0, len(articles), 2):
        rows.append("  <tr>")
        rows.append(render_card(articles[idx]))
        if idx + 1 < len(articles):
            rows.append(render_card(articles[idx + 1]))
        else:
            rows.append('    <td width="50%"></td>')
        rows.append("  </tr>")
    rows.append("</table>")
    return "\n".join(rows)


def update_readme(grid_html: str) -> None:
    """Met à jour la section entre DEVTO:START et DEVTO:END dans README.md."""
    content = README_PATH.read_text(encoding="utf-8")
    pattern = re.compile(
        rf"{re.escape(START_MARKER)}.*?{re.escape(END_MARKER)}",
        re.DOTALL,
    )
    if not pattern.search(content):
        raise ValueError("Markers DEVTO:START / DEVTO:END missing in README.md")
    replacement = f"{START_MARKER}\n{grid_html}\n{END_MARKER}"
    updated = pattern.sub(lambda _m: replacement, content, count=1)
    README_PATH.write_text(updated, encoding="utf-8", newline="\n")


def main() -> None:
    articles = fetch_articles()
    if len(articles) < 1:
        raise RuntimeError("DEV.to API returned 0 articles")
    update_readme(render_grid(articles))
    print(f"Synced {len(articles)} DEV.to articles into README.md")


if __name__ == "__main__":
    main()
