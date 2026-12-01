#!/usr/bin/env python3
"""Build website tĩnh từ các trang Python và bài viết Markdown phân cấp.

Chạy `python build.py` để tạo thư mục dist/.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import shutil
import unicodedata
from datetime import date, datetime
from pathlib import Path
from urllib.parse import quote
from xml.etree.ElementTree import Element, SubElement, tostring

import markdown
from config import NAVIGATION, SITE

ROOT = Path(__file__).resolve().parent
CONTENT = ROOT / "content"
BLOG_CONTENT = CONTENT / "blog"
STATIC = ROOT / "static"
OUTPUT = ROOT / "dist"

AVATAR_FALLBACK = (
    "data:image/svg+xml;utf8,"
    "<svg xmlns='http://www.w3.org/2000/svg' width='200' height='220' viewBox='0 0 200 220'>"
    "<rect width='200' height='220' fill='%23edf3ee'/>"
    "<circle cx='100' cy='82' r='36' fill='%2391c8ad'/>"
    "<path d='M36 205c8-40 34-60 64-60s56 20 64 60' fill='%2391c8ad'/>"
    "</svg>"
)


def slugify(text: str) -> str:
    """Chuẩn hóa chuỗi (hỗ trợ cả tiếng Việt) thành slug URL an toàn."""
    text = text.replace("đ", "d").replace("Đ", "d")
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9-]+", "-", text.lower()).strip("-") or "untitled"


def humanize_slug(name: str) -> str:
    """Chuyển tên thư mục/file thành tiêu đề dễ đọc."""
    return name.replace("-", " ").replace("_", " ").strip().title()


def render_markdown(body: str) -> str:
    """Chuyển nội dung Markdown sang HTML5."""
    return markdown.markdown(
        body,
        extensions=["fenced_code", "tables", "toc", "sane_lists"],
        output_format="html5",
    )


def parse_front_matter(source: str, fallback_title: str) -> tuple[dict, str]:
    """Đọc metadata YAML đơn giản; không cần cài thêm PyYAML."""
    metadata = {}
    body = source
    if source.startswith("---"):
        parts = source.split("---", 2)
        if len(parts) == 3:
            for line in parts[1].strip().splitlines():
                if ":" not in line:
                    continue
                key, value = line.split(":", 1)
                value = value.strip().strip('"').strip("'")
                if value.startswith("[") and value.endswith("]"):
                    value = [
                        x.strip().strip('"').strip("'")
                        for x in value[1:-1].split(",")
                        if x.strip()
                    ]
                elif value.lower() in ("true", "false"):
                    value = value.lower() == "true"
                metadata[key.strip()] = value
            body = parts[2].lstrip()
    metadata.setdefault("title", fallback_title)
    metadata.setdefault("date", date.today().isoformat())
    metadata.setdefault("description", "")
    metadata.setdefault("tags", [])
    if isinstance(metadata["tags"], str):
        metadata["tags"] = [metadata["tags"]]
    return metadata, body


def load_blog_tree(include_drafts: bool = False) -> tuple[list[dict], dict[tuple[str, ...], dict]]:
    """Quét đệ quy content/blog/ để lấy toàn bộ bài viết và cây chủ đề phân cấp."""
    BLOG_CONTENT.mkdir(parents=True, exist_ok=True)
    posts: list[dict] = []
    topic_meta_overrides: dict[tuple[str, ...], dict] = {}
    active_topic_paths: set[tuple[str, ...]] = {()}

    for path in sorted(BLOG_CONTENT.rglob("*.md")):
        rel = path.relative_to(BLOG_CONTENT)
        raw_dir_parts = rel.parent.parts
        dir_slugs = tuple(slugify(p) for p in raw_dir_parts)

        metadata, body = parse_front_matter(path.read_text(encoding="utf-8"), humanize_slug(path.stem))
        if metadata.get("draft", False) and not include_drafts:
            continue

        if path.stem in ("_index", "index") and dir_slugs:
            topic_meta_overrides[dir_slugs] = {
                "title": str(metadata.get("title") or humanize_slug(raw_dir_parts[-1])),
                "description": str(metadata.get("description") or ""),
            }
            for i in range(1, len(dir_slugs) + 1):
                active_topic_paths.add(dir_slugs[:i])
            continue

        for i in range(1, len(dir_slugs) + 1):
            active_topic_paths.add(dir_slugs[:i])

        post_slug = slugify(str(metadata.get("slug") or path.stem))
        url_parts = ["blog", *dir_slugs, post_slug]
        url = "/" + "/".join(quote(p) for p in url_parts) + "/"
        rel_html_path = "/".join([*url_parts, "index.html"])

        rendered = render_markdown(body)
        posts.append({
            **metadata,
            "slug": post_slug,
            "topic_parts": dir_slugs,
            "raw_dir_parts": raw_dir_parts,
            "date": str(metadata["date"]),
            "tags": metadata["tags"],
            "body_html": rendered,
            "plain_text": re.sub(r"<[^>]+>", " ", rendered),
            "url": url,
            "rel_html_path": rel_html_path,
        })

    posts = sorted(posts, key=lambda item: item["date"], reverse=True)

    topics: dict[tuple[str, ...], dict] = {}
    for parts in sorted(active_topic_paths, key=lambda p: (len(p), p)):
        if not parts:
            title = "Blog"
            description = "Notes, tutorials, and ideas across topics."
            url = "/blog/"
            rel_html = "blog/index.html"
        else:
            override = topic_meta_overrides.get(parts, {})
            sample_raw = next(
                (p["raw_dir_parts"][len(parts) - 1] for p in posts if p["topic_parts"][:len(parts)] == parts),
                parts[-1],
            )
            title = override.get("title") or humanize_slug(sample_raw)
            description = override.get("description") or ""
            url = "/blog/" + "/".join(quote(p) for p in parts) + "/"
            rel_html = "blog/" + "/".join(parts) + "/index.html"

        topics[parts] = {
            "parts": parts,
            "title": title,
            "description": description,
            "url": url,
            "rel_html_path": rel_html,
            "children": [],
            "posts": [p for p in posts if p["topic_parts"][:len(parts)] == parts],
        }

    for parts, node in topics.items():
        if parts:
            parent = parts[:-1]
            if parent in topics:
                topics[parent]["children"].append(node)

    for post in posts:
        chain = [topics[post["topic_parts"][:i]] for i in range(len(post["topic_parts"]) + 1)]
        post["breadcrumbs"] = chain
        post["topic_label"] = " / ".join(t["title"] for t in chain[1:])

    return posts, topics


def load_section_page(
    section: str,
    default_title: str,
    default_heading: str,
    fallback_md: str,
    include_drafts: bool = False,
) -> tuple[str, str, str, str, str]:
    """Đọc nội dung trang từ thư mục riêng content/<section>/."""
    section_dir = CONTENT / section
    section_dir.mkdir(parents=True, exist_ok=True)

    index_file = section_dir / "index.md"
    md_files = [index_file] if index_file.exists() else sorted(section_dir.glob("*.md"))

    sections_html: list[str] = []
    meta: dict = {}

    for idx, path in enumerate(md_files):
        file_meta, body = parse_front_matter(path.read_text(encoding="utf-8"), humanize_slug(path.stem))
        if file_meta.get("draft", False) and not include_drafts:
            continue
        if not meta:
            meta = file_meta
        rendered = render_markdown(body)
        if idx > 0 and "title" in file_meta:
            rendered = f"<h2>{esc(file_meta['title'])}</h2>\n{rendered}"
        sections_html.append(rendered)

    if not sections_html:
        return (
            default_title,
            default_title.upper(),
            default_heading,
            "",
            render_markdown(fallback_md),
        )

    title = str(meta.get("title") or default_title)
    eyebrow = str(meta.get("eyebrow") or default_title.upper())
    heading = str(meta.get("heading") or meta.get("title") or default_heading)
    description = str(meta.get("description") or "")
    return title, eyebrow, heading, description, "\n".join(sections_html)


def esc(value) -> str:
    """Escape dữ liệu metadata trước khi chèn vào HTML."""
    return html.escape(str(value), quote=True)


def page_shell(title: str, content: str, active: str = "") -> str:
    """Tạo HTML shell chung với navigation và hỗ trợ dark mode."""
    nav = "".join(
        f'<a class="nav-link {"active" if label == active else ""}" href="{url}">{label}</a>'
        for label, url in NAVIGATION
    )
    return f"""<!doctype html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="{esc(SITE["description"])}">
<title>{esc(title)} · {esc(SITE["name"])}</title>
<link rel="stylesheet" href="/static/style.css">
<link rel="alternate" type="application/rss+xml" href="/feed.xml">
<link rel="icon" href="/static/favicon.svg" type="image/svg+xml">
<script>
(() => {{
 const saved=localStorage.getItem('theme');
 document.documentElement.dataset.theme=saved || (matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light');
}})();
</script>
<script defer src="/static/site.js"></script>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.css">
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.js"></script>
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/contrib/auto-render.min.js"
 onload="renderMathInElement(document.body,{{delimiters:[{{left:'$$',right:'$$',display:true}},{{left:'\\\\(',right:'\\\\)',display:false}}]}});"></script>
</head><body>
<header class="site-header"><a class="brand" href="/">{esc(SITE["name"])}</a>
<nav class="main-nav" aria-label="Main navigation">{nav}</nav>
<button class="theme-toggle" id="theme-toggle" aria-label="Toggle color theme">◐</button></header>
<main class="container">{content}</main>
<footer class="site-footer"><span>© {datetime.now().year} {esc(SITE["name"])}</span>
<span>Built with Python · Hosted on GitHub Pages</span></footer>
</body></html>"""


def write_page(relative: str, title: str, content: str, active: str = "") -> None:
    """Ghi HTML vào dist theo cấu trúc URL thân thiện."""
    target = OUTPUT / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(page_shell(title, content, active), encoding="utf-8")


def render_breadcrumbs(chain: list[dict], include_current: bool = True) -> str:
    """Sinh thanh điều hướng phân cấp cho chủ đề và bài viết."""
    items = chain if include_current else chain[:-1]
    links = [f'<a href="{node["url"]}">{esc(node["title"])}</a>' for node in items]
    return f'<nav class="breadcrumbs" aria-label="Breadcrumb">{" / ".join(links)}</nav>'


def render_subtopics(children: list[dict], heading: str = "Topics") -> str:
    """Sinh danh sách liên kết tới các thư mục chủ đề con."""
    if not children:
        return ""
    chips = "".join(
        f'<a class="topic-chip" href="{child["url"]}">'
        f'<span>{esc(child["title"])}</span>'
        f'<span class="topic-count">{len(child["posts"])}</span></a>'
        for child in children
    )
    return f'<div class="topic-bar"><span class="eyebrow">{esc(heading)}</span><div class="topic-list">{chips}</div></div>'


def post_card(post: dict) -> str:
    """Sinh card bài viết kèm đường dẫn chủ đề và tags."""
    tags = " ".join(f'<span class="tag">{esc(tag)}</span>' for tag in post["tags"])
    topic_link = ""
    if len(post["breadcrumbs"]) > 1:
        leaf_topic = post["breadcrumbs"][-1]
        topic_link = f' · <a class="topic-badge" href="{leaf_topic["url"]}">{esc(post["topic_label"])}</a>'
    summary = post["description"] or post["plain_text"][:180].strip()
    return f"""<article class="post-card">
<div class="post-meta">{esc(post["date"])}{topic_link} {tags}</div>
<h3><a href="{post["url"]}">{esc(post["title"])}</a></h3>
<p>{esc(summary)}</p><a class="read-link" href="{post["url"]}">Read article →</a>
</article>"""


def build_home_page(posts: list[dict], include_drafts: bool = False) -> str:
    """Dựng trang Home kiểu học thuật 2 cột: Sidebar trái + About Me phải."""
    _, _, home_heading, _, home_body_html = load_section_page(
        "home",
        "Home",
        "About Me",
        f"I am a {SITE['role']} based in {SITE['location']}. Edit `content/home/index.md` to update your biography.",
        include_drafts,
    )

    avatar_src = esc(SITE.get("avatar") or "/static/headshot.jpg")
    contact_lines = [
        f'Email: <a href="mailto:{esc(SITE["email"])}">{esc(SITE["email"])}</a>'
    ]
    if SITE.get("office"):
        contact_lines.append(f'Office: {esc(SITE["office"])}')
    if SITE.get("location"):
        contact_lines.append(f'Location: {esc(SITE["location"])}')
    contact_html = "<br>".join(contact_lines)

    links = SITE.get("sidebar_links") or []
    links_html = ""
    if links:
        items = "".join(
            f'<li><a href="{esc(url)}">{esc(label)}</a></li>' for label, url in links if url
        )
        links_html = f'<h3>Links</h3><ul class="linked-list">{items}</ul>'

    recent_html = ""
    if posts:
        recent_cards = "".join(post_card(p) for p in posts[:3])
        recent_html = f"""<section class="home-recent">
<div class="section-heading"><h2>Recent Notes &amp; Blog</h2>
<a class="read-link" href="/blog/">All posts →</a></div>
<div class="post-list">{recent_cards}</div></section>"""

    return f"""<div class="home-layout">
<aside class="sidebar">
<img class="headshot" src="{avatar_src}" alt="{esc(SITE["name"])}" onerror="this.onerror=null;this.src='{AVATAR_FALLBACK}';">
<h3>Contact Information</h3>
<p>{contact_html}</p>
{links_html}
</aside>
<div class="home-content">
<div class="article-body home-bio">
<h2>{esc(home_heading)}</h2>
{home_body_html}
</div>
{recent_html}
</div>
</div>"""


def build(posts: list[dict], topics: dict[tuple[str, ...], dict], include_drafts: bool = False) -> None:
    """Sinh các trang, cây chủ đề blog, search index, RSS feed và sitemap."""
    if OUTPUT.exists():
        shutil.rmtree(OUTPUT)
    shutil.copytree(STATIC, OUTPUT / "static")

    # 1. Trang chủ 2 cột kiểu học thuật
    write_page("index.html", "Home", build_home_page(posts, include_drafts), "Home")

    # 2. Trang gốc /blog/
    root_topic = topics[()]
    root_subtopics_html = render_subtopics(root_topic["children"], "Topics")
    cards = "".join(post_card(p) for p in posts) or (
        "<p>No articles yet. Add a Markdown file to <code>content/blog/</code>.</p>"
    )
    blog = f"""<section class="page-intro"><p class="eyebrow">KNOWLEDGE & NOTES</p><h1>Blog</h1>
<p class="lead">Notes, tutorials, and ideas across research topics.</p>
{root_subtopics_html}
<label class="search-box"><span>⌕</span><input id="blog-search" type="search" placeholder="Search articles, topics, tags..."></label>
<p class="search-hint" id="search-status">Showing {len(posts)} articles</p></section>
<div class="post-list" id="post-list">{cards}</div>"""
    write_page("blog/index.html", "Blog", blog, "Blog")

    # 3. Các trang chủ đề và chủ đề con
    for parts, node in topics.items():
        if not parts:
            continue
        chain = [topics[parts[:i]] for i in range(len(parts) + 1)]
        breadcrumbs_html = render_breadcrumbs(chain, include_current=False)
        subtopics_html = render_subtopics(node["children"], "Subtopics")
        lead_html = f'<p class="lead">{esc(node["description"])}</p>' if node["description"] else ""
        topic_cards = "".join(post_card(p) for p in node["posts"]) or (
            "<p>No articles in this topic yet.</p>"
        )
        topic_page = f"""<section class="page-intro">{breadcrumbs_html}
<p class="eyebrow">TOPIC · {len(node["posts"])} ARTICLES</p>
<h1>{esc(node["title"])}</h1>{lead_html}{subtopics_html}</section>
<div class="post-list">{topic_cards}</div>"""
        write_page(node["rel_html_path"], f'{node["title"]} · Blog', topic_page, "Blog")

    # 4. Trang chi tiết từng bài viết
    for post in posts:
        tag_html = " ".join(f'<span class="tag">{esc(t)}</span>' for t in post["tags"])
        breadcrumbs_html = render_breadcrumbs(post["breadcrumbs"], include_current=True)
        parent_topic = post["breadcrumbs"][-1]
        article = f"""<article class="article">{breadcrumbs_html}
<header class="article-header"><p class="eyebrow">{esc(post["date"])}</p><h1>{esc(post["title"])}</h1>
<p class="lead">{esc(post["description"])}</p><div class="tag-row">{tag_html}</div></header>
<div class="article-body">{post["body_html"]}</div>
<div class="article-end"><a href="{parent_topic["url"]}">← Back to {esc(parent_topic["title"])}</a></div></article>"""
        write_page(post["rel_html_path"], post["title"], article, "Blog")

    # 5. Các trang Research, Teaching, About đọc từ Markdown riêng
    markdown_sections = {
        "research": (
            "Research",
            "Research interests",
            "Add projects and publications in `content/research/index.md`.",
        ),
        "teaching": (
            "Teaching",
            "Teaching",
            "Edit `content/teaching/index.md` to update teaching materials.",
        ),
        "about": (
            "About",
            "About me",
            f"I am {SITE['name']}, based in {SITE['location']}. Edit `content/about/index.md` to update.",
        ),
    }
    for slug, (default_title, default_heading, fallback_md) in markdown_sections.items():
        title, eyebrow, heading, description, body_html = load_section_page(
            slug, default_title, default_heading, fallback_md, include_drafts
        )
        lead_html = f'<p class="lead">{esc(description)}</p>' if description else ""
        page_html = (
            f'<section class="page-intro"><p class="eyebrow">{esc(eyebrow)}</p>'
            f'<h1>{esc(heading)}</h1>{lead_html}</section>'
            f'<div class="prose article-body">{body_html}</div>'
        )
        write_page(f"{slug}/index.html", title, page_html, default_title)

    # 6. Các trang CV, Contact
    simple_pages = {
        "cv": (
            "CV",
            "Curriculum Vitae",
            f'<p>Download my latest CV: <a class="button primary" href="{esc(SITE["cv"])}">Download CV (PDF)</a></p>',
        ),
        "contact": (
            "Contact",
            "Get in touch",
            f'<p>Email: <a href="mailto:{esc(SITE["email"])}">{esc(SITE["email"])}</a></p><p><a href="{esc(SITE["github"])}">GitHub</a></p>',
        ),
    }
    for slug, (title, heading, inner_html) in simple_pages.items():
        write_page(
            f"{slug}/index.html",
            title,
            f'<section class="page-intro"><p class="eyebrow">{title.upper()}</p><h1>{heading}</h1><div class="prose">{inner_html}</div></section>',
            title,
        )

    # 7. Search index, RSS & Sitemap
    index = [{
        "title": p["title"],
        "description": p["description"],
        "date": p["date"],
        "tags": p["tags"],
        "topic": p["topic_label"],
        "topic_url": p["breadcrumbs"][-1]["url"] if len(p["breadcrumbs"]) > 1 else "",
        "url": p["url"],
        "text": p["plain_text"],
    } for p in posts]
    (OUTPUT / "search-index.json").write_text(
        json.dumps(index, ensure_ascii=False), encoding="utf-8"
    )

    rss = Element("rss", {"version": "2.0"})
    channel = SubElement(rss, "channel")
    SubElement(channel, "title").text = SITE["name"] + " — Blog"
    SubElement(channel, "link").text = SITE["url"].rstrip("/") + "/blog/"
    SubElement(channel, "description").text = SITE["description"]
    for p in posts:
        item = SubElement(channel, "item")
        SubElement(item, "title").text = p["title"]
        SubElement(item, "link").text = SITE["url"].rstrip("/") + p["url"]
        SubElement(item, "description").text = p["description"]
        SubElement(item, "guid").text = SITE["url"].rstrip("/") + p["url"]
    (OUTPUT / "feed.xml").write_bytes(tostring(rss, encoding="utf-8", xml_declaration=True))

    sitemap = Element("urlset", {"xmlns": "http://www.sitemaps.org/schemas/sitemap/0.9"})
    urls = ["/", "/research/", "/blog/", "/teaching/", "/cv/", "/about/", "/contact/"]
    urls.extend(node["url"] for parts, node in topics.items() if parts)
    urls.extend(p["url"] for p in posts)
    for url in urls:
        node = SubElement(sitemap, "url")
        SubElement(node, "loc").text = SITE["url"].rstrip("/") + url
    (OUTPUT / "sitemap.xml").write_bytes(tostring(sitemap, encoding="utf-8", xml_declaration=True))
    (OUTPUT / ".nojekyll").write_text("", encoding="utf-8")
    print(f"Build complete: {len(posts)} blog posts across {len(topics) - 1} topics in {OUTPUT}")


def main() -> None:
    """Đọc tùy chọn build và chạy quá trình sinh website."""
    parser = argparse.ArgumentParser(description="Build the personal website.")
    parser.add_argument(
        "--include-drafts",
        action="store_true",
        help="Include posts and sections marked draft: true.",
    )
    args = parser.parse_args()
    posts, topics = load_blog_tree(args.include_drafts)
    build(posts, topics, args.include_drafts)


if __name__ == "__main__":
    main()