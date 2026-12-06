"""Build the static site and add blog posts from UTF-8 text files."""

import argparse
from dataclasses import dataclass
from datetime import date
from html import escape
from pathlib import Path
import re
import shutil


ROOT = Path(__file__).resolve().parents[1]
LANGUAGE_SWITCH = {"en": "Show original", "es": "Versión en castellano"}
MONTHS = {
    "en": "January February March April May June July August September October November December".split(),
    "es": "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split(),
}
EXISTING_POSTS = (
    ("speech-graphs", "Speech graphs and referentiality", "2026-06-09"),
    ("lexical-meaning", "Lexical meaning is lower dimensional in psychosis", "2026-05-23"),
)


@dataclass(frozen=True)
class Translation:
    title: str
    paragraphs: list[str]


@dataclass(frozen=True)
class Post:
    slug: str
    date: date
    translations: dict[str, Translation]


def read_posts():
    posts = []
    for folder in sorted((ROOT / "posts").iterdir()):
        if not folder.is_dir():
            continue
        match = re.fullmatch(r"(\d{4}-\d{2}-\d{2})-([a-z0-9]+(?:-[a-z0-9]+)*)", folder.name)
        if not match:
            raise ValueError(f"{folder.name}: use YYYY-MM-DD-post-slug for the folder name")
        try:
            published = date.fromisoformat(match[1])
        except ValueError as error:
            raise ValueError(f"{folder.name}: invalid publication date") from error

        translations = {}
        for language in LANGUAGE_SWITCH:
            path = folder / f"{language}.txt"
            if path.is_file():
                title, _, body = path.read_text(encoding="utf-8-sig").strip().partition("\n")
                if not title.strip() or not body.strip():
                    raise ValueError(f"{folder.name}/{path.name}: include a title and body")
                paragraphs = re.split(r"\n[ \t]*\n(?:[ \t]*\n)*", body.strip())
                translations[language] = Translation(title.strip(), paragraphs)
        if not translations:
            raise ValueError(f"{folder.name}: add en.txt, es.txt, or both")
        posts.append(Post(folder.name, published, translations))
    return sorted(posts, key=lambda post: (post.date, post.slug), reverse=True)


def post_url(post, language):
    return f"{post.slug}-{language}.html"


def primary_language(post):
    return next(iter(post.translations))


def date_html(published, language):
    month = MONTHS[language][published.month - 1]
    if language == "es":
        label = f"{published.day} de {month} de {published.year}"
    else:
        label = f"{month} {published.day}, {published.year}"
    return f"""<span class="meta-date">
              <svg class="clock-icon" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="8"></circle><path d="M12 7v5l3 2"></path></svg>
              <time datetime="{published.isoformat()}">{label}</time>
            </span>"""


def article_page(post, language, recent):
    translation = post.translations[language]
    title = escape(translation.title)
    spanish = language == "es"
    home_label = "Página principal" if spanish else "Main page"
    recent_label = "Entradas recientes" if spanish else "Recent posts"
    current_label = "Entrada actual" if spanish else "Current post"
    other = "en" if spanish else "es"
    switch = ""
    if other in post.translations:
        switch = (
            f'<a class="lang-toggle" href="{post_url(post, other)}"'
            f' hreflang="{other}" lang="{other}">{LANGUAGE_SWITCH[other]}</a>'
        )
    body = "\n".join(f"<p>{escape(paragraph)}</p>" for paragraph in translation.paragraphs)
    return f"""<!DOCTYPE html>
<html lang="{language}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title} — Claudio Palominos</title>
  <link rel="icon" href="../assets/img/favicon.ico">
  <link href="https://fonts.googleapis.com/css?family=Saira+Extra+Condensed:600,700&display=swap" rel="stylesheet">
  <link href="https://fonts.googleapis.com/css?family=Muli:400,400i,700,800&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="post.css">
</head>
<body>
  <aside class="sidebar">
    <p class="name">Claudio <span>Palominos</span></p>
    <p class="subheading">Blog</p>
    <nav class="navlinks">
      <a href="../">{home_label}</a>
      <a href="./">Blog</a>
      <a href="{post_url(post, language)}" aria-current="true">{current_label}</a>
    </nav>
    <section class="latest-posts" aria-labelledby="latest-posts-title">
      <h2 id="latest-posts-title">{recent_label}</h2>
      <ol>
{recent}
      </ol>
    </section>
  </aside>
  <main class="layout">
    <article class="content">
      <header class="post-header">
        <h1 class="post-title">{title}</h1>
        <p class="post-meta">{date_html(post.date, language)}</p>
        {switch}
      </header>
      <div class="blog-body">
{body}
      </div>
    </article>
  </main>
</body>
</html>
"""


def post_card(post):
    language = primary_language(post)
    translation = post.translations[language]
    title = escape(translation.title)
    url = post_url(post, language)
    excerpt = " ".join(translation.paragraphs[0].split())
    if len(excerpt) > 200:
        excerpt = excerpt[:200].rsplit(" ", 1)[0] + "…"
    label = "Seguir leyendo" if language == "es" else "Continue reading"
    return f"""        <article class="post-card" lang="{language}">
          <h3 class="post-title"><a href="{url}">{title}</a></h3>
          <p class="post-meta">{date_html(post.date, language)}</p>
          <p class="post-excerpt">{escape(excerpt)}</p>
          <a class="continue-reading" href="{url}" aria-label="{label} · {title}">{label} <span aria-hidden="true">→</span></a>
        </article>"""


def replace_section(page, section, content):
    start = f"<!-- {section}:start -->"
    end = f"<!-- {section}:end -->"
    before, remainder = page.split(start, 1)
    _, after = remainder.split(end, 1)
    return f"{before}{start}\n{content}\n        {end}{after}"


def build_site(output):
    posts = read_posts()
    # Copy the existing public site, keeping source files and build tools private to the repository.
    shutil.copytree(
        ROOT, output,
        ignore=shutil.ignore_patterns(".git", ".github", "__pycache__", "scripts", "posts", "README.md"),
    )
    blog = output / "blog"
    links = [
        (post_url(post, primary_language(post)), post.translations[primary_language(post)].title,
         primary_language(post), post.date.isoformat())
        for post in posts
    ]
    links.extend((f"{slug}.html", title, "en", published)
                 for slug, title, published in EXISTING_POSTS)
    links.sort(key=lambda link: link[3], reverse=True)
    recent = "\n".join(
        f'        <li><a href="{url}" lang="{language}">{escape(title)}</a></li>'
        for url, title, language, _ in links[:10]
    )
    for page in blog.glob("*.html"):
        source = replace_section(page.read_text(encoding="utf-8"), "recent-posts", recent)
        if page.name == "index.html":
            existing_cards = re.findall(r'        <article class="post-card">.*?</article>', source, re.S)
            cards = existing_cards + [post_card(post) for post in posts]
            cards.sort(key=lambda card: re.search(r'datetime="([^"]+)"', card)[1], reverse=True)
            source = replace_section(source, "post-cards", "\n\n".join(cards))
        page.write_text(source, encoding="utf-8")
    for post in posts:
        for language in post.translations:
            (blog / post_url(post, language)).write_text(
                article_page(post, language, recent), encoding="utf-8"
            )
    (output / ".nojekyll").touch()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New output directory outside the checkout")
    args = parser.parse_args()
    output = args.output.resolve()
    if output.is_relative_to(ROOT) or output.exists():
        parser.error("output must be a new directory outside the checkout")
    try:
        build_site(output)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Could not build blog: {error}\n")


if __name__ == "__main__":
    main()
