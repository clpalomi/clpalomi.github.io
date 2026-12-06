# clpalomi.github.io

Personal webpage

## Workstack subdomain migration

The focused-work tracker now lives at `https://workstack.claudiopalominos.com/` instead of the previous `/work-stack/` path on the main site.


## Publish a blog post

1. Create a folder named `YYYY-MM-DD-post-slug` inside [`posts/`](posts/).
   Use the publication date and a lowercase slug with hyphens, for example
   `2026-12-06-field-notes`.
2. Upload `en.txt` for English, `es.txt` for Spanish, or both in the same folder.
   Save each as UTF-8. Put the title on the first line and the article beneath
   it. Leave a blank line between paragraphs.
3. Commit both files together to `main` or merge them through a pull request.
   Once the hosting build is configured, it builds the article and updates the
   blog index and recent posts automatically. When both files are present, readers can switch
   languages from either version. To edit an entry, replace its text in the
   same folder so its URL stays the same.

### Configure the hosting build once

- **GitHub Pages**. Once the workflow is on `main`, open **Settings → Pages**
  and select **GitHub Actions** as the source. Keep the existing custom domain
  configured there. If the first run happened before switching the source, run
  **Build and deploy GitHub Pages** from the **Actions** tab.
- **Cloudflare Workers Builds**. If the custom domain is served by
  `personal-site`, set the build command below and point the existing
  deployment's static assets directory at `dist`. Keep the existing Worker
  name and custom domain settings. Run from the repository root on a fresh
  checkout.

```sh
site_dir="$(mktemp -d)/site"
python3 scripts/build_blog.py "$site_dir" && mv "$site_dir" dist
```

### Preview locally

Run from the repository root:

```sh
site_dir="$(mktemp -d)/site"
python3 scripts/build_blog.py "$site_dir"
python3 -m http.server 3000 --directory "$site_dir"
```
