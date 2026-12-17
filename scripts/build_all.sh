#!/usr/bin/env bash
# Rebuild deploy/site (layout + base text) and refresh the editor files in content/pages/.
# Staff edits in content/ are NOT applied here; scripts/build_deploy.sh applies them to a copy when deploying.
set -euo pipefail
cd "$(dirname "$0")/.."
S=deploy/site
python3 scripts/uvc_pages.py $S
python3 scripts/exhibitions_pages.py $S
python3 scripts/news_pages.py $S
python3 scripts/engineering_pages.py $S
python3 scripts/apply_nav.py $S
python3 scripts/seo_enhance.py $S docs/seo/pages.json
python3 scripts/place_videos.py $S
python3 scripts/light_accents.py $S
python3 scripts/footer.py $S
python3 scripts/selection_guide.py $S
python3 scripts/build_langs.py $S
python3 scripts/india_pages.py $S
python3 scripts/lamp_finder.py build $S
node scripts/i18n_en.js $S
python3 scripts/india_nav.py $S
python3 scripts/crumbs.py $S
python3 scripts/seo_trim.py $S
python3 scripts/sitemap_lastmod.py $S
python3 scripts/cms_sync.py $S
