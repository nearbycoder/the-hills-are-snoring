#!/bin/zsh
# Puts the website and the browser version online: tools/publish.sh [--dry]
# Takes site/ and the builds Web and WebPhone out of $HILLS_OUT (or build/), puts them together in $HILLS_OUT/pages/ and pushes that to the branch gh-pages, as its only commit: the builds are large, and nobody needs the old ones.
# --dry stops before the push, so that the result can be tried with any small web server. $HILLS_NOTE is added to the message of the commit. Needs a python3 ($PYTHON), with numpy if the sounds have not been made yet.
set -eu; R=${0:A:h:h}; O=${HILLS_OUT:-$R/build}; P=$O/pages; PY=${PYTHON:-python3}
for n in $R/site/index.html $O/web/Build $O/web-phone/Build; do [ -e $n ] || { echo "missing: $n"; echo "first: tools/build.sh Web WebPhone"; exit 1; }; done
[ -f $O/audio/index.json ] || $PY $R/tools/web/audio.py $O/audio
rm -rf $P; mkdir -p $P; rsync -a --exclude .DS_Store --exclude __pycache__ --exclude '*.py' --exclude '*.md' $R/site/ $P/; $PY $R/tools/web/play.py --desktop $O/web --phone $O/web-phone --audio $O/audio --out $P/play; touch $P/.nojekyll
[ "${1:-}" = --dry ] && { echo "ready in $P"; exit; }
url=$(git -C $R remote get-url origin); version=$(sed -n 's/.*Version = "\(.*\)";/\1/p' $R/game/Assets/Editor/Setup.cs)
cd $P; git init -q -b gh-pages; git config user.name "$(git -C $R config user.name)"; git config user.email "$(git -C $R config user.email)"; git add -A; note=(); [ -n "${HILLS_NOTE:-}" ] && note=(-m "$HILLS_NOTE"); git commit -qm "Website and browser version $version, from $(git -C $R rev-parse --short HEAD)" $note; git push -f $url gh-pages
