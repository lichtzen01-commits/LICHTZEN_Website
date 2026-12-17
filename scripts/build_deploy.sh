#!/usr/bin/env bash
# Build the site that is deployed: the pages in deploy/site plus the staff edits from content/.
# Usage: scripts/build_deploy.sh <copy of deploy/site>      (never run it on deploy/site itself)
set -euo pipefail
S="$1"
cd "$(dirname "$0")/.."
export LTZ_CMS_I18N="${LTZ_CMS_I18N:-$(mktemp -d)}"
python3 scripts/uvc_pages.py "$S"
python3 scripts/exhibitions_pages.py "$S"
python3 scripts/news_pages.py "$S"
python3 scripts/engineering_pages.py "$S"
python3 scripts/apply_nav.py "$S"
python3 scripts/cms_apply.py "$S" --seo-out "$LTZ_CMS_I18N/seo_pages.json"
python3 scripts/seo_enhance.py "$S" "$LTZ_CMS_I18N/seo_pages.json"
python3 scripts/place_videos.py "$S"
python3 scripts/light_accents.py "$S"
python3 scripts/footer.py "$S"
python3 scripts/selection_guide.py "$S"
python3 scripts/cms_apply.py "$S"
python3 scripts/build_langs.py "$S"
python3 scripts/india_pages.py "$S"
python3 scripts/lamp_finder.py build "$S"
node scripts/i18n_en.js "$S"
python3 scripts/india_nav.py "$S"
python3 scripts/crumbs.py "$S"
python3 scripts/defer_menu_images.py "$S"
python3 scripts/seo_trim.py "$S"
python3 scripts/sitemap_lastmod.py "$S" --no-save
