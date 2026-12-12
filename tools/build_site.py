"""Fetch the published Lovable build of the MIA anatomy landing page, apply the
copy edits, and write a self-contained static site into the repository root.

Edits applied (nothing else changes):
  1. Audience line: "هل خلصت سنة أولى أو سنة تانية علاج طبيعي..." -> "هل انت طالب أو خريج علاج طبيعي..."
  2. Every price removed: the two price cards, the offer countdown, the
     "ينتهي سعر العرض بانتهاء العداد" line, the "السعر الخاص متاح حتى ..." note,
     and the "FOR 3 DAYS ONLY" badge that only announced the price offer.
  3. Media and bundle paths rewritten to local copies; Lovable badge and its
     analytics script dropped.
  4. The catch-all route renders the landing page, so the single-page build
     works at the /anatomy-vision/ project path instead of its own 404.
"""

import os
import re
import sys
import urllib.request

BASE = "https://anatomy-vision.lovable.app"
SITE = "https://ashrafalas81-debug.github.io/anatomy-vision/"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def fetch(path):
    req = urllib.request.Request(BASE + path, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=180) as r:
        return r.read()


def write(rel, data):
    dest = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(dest) or ROOT, exist_ok=True)
    mode = "wb" if isinstance(data, bytes) else "w"
    with open(dest, mode) as f:
        f.write(data)
    print("wrote", rel, len(data))


def patch_js(js):
    before = len(js)

    old_aud = '"هل خلصت سنة أولى أو سنة تانية علاج طبيعي..."'
    if old_aud not in js:
        sys.exit("audience line not found - the bundle changed, review the patch")
    js = js.replace(old_aud, '"هل انت طالب أو خريج علاج طبيعي..."')

    badge = (
        'c.jsx("div",{className:"flex items-center justify-center gap-2 mb-6",children:'
        'c.jsxs("div",{className:"inline-flex items-center gap-2 bg-destructive/10 text-destructive '
        'text-xs font-bold px-4 py-2 rounded-full border border-destructive/20",children:['
        'c.jsx(yf,{className:"w-4 h-4 animate-pulse"}),"FOR 3 DAYS ONLY",'
        'c.jsx(yf,{className:"w-4 h-4 animate-pulse"})]})}),'
    )
    if badge not in js:
        sys.exit("offer badge not found - the bundle changed, review the patch")
    js = js.replace(badge, "")

    start = 'c.jsxs("div",{className:"grid grid-cols-1 sm:grid-cols-2 gap-3 mb-7",children:['
    end_marker = 'children:"ينتهي سعر العرض بانتهاء العداد"}),'
    i = js.find(start)
    j = js.find(end_marker)
    if i == -1 or j == -1 or j < i:
        sys.exit("price block not found - the bundle changed, review the patch")
    j += len(end_marker)
    span = js[i:j]
    if "SN,{}" not in span or "2500" not in span or "1000" not in span:
        sys.exit("price block does not look like the expected price block - review the patch")
    js = js[:i] + js[j:]

    note = (
        ',c.jsxs("div",{className:"bg-destructive/10 rounded-xl p-4 flex items-start gap-3 '
        'border border-destructive/20",children:[c.jsx(o2,{className:"w-5 h-5 text-destructive '
        'shrink-0 mt-0.5"}),c.jsx("p",{className:"text-xs md:text-sm font-cairo font-bold '
        'leading-relaxed",children:"السعر الخاص متاح حتى انتهاء العداد أو اكتمال الأماكن '
        'المخصصة للعرض — أيهما أقرب."})]})'
    )
    if note not in js:
        sys.exit("price note not found - the bundle changed, review the patch")
    js = js.replace(note, "")

    # The published build is a single-page app whose router only matches "/",
    # so on a project Pages URL (/anatomy-vision/) it rendered its own 404.
    # Point the catch-all route at the landing page instead.
    not_found = 'c.jsx(Yl,{path:"*",element:c.jsx(RN,{})})'
    if js.count(not_found) != 1:
        sys.exit("catch-all route not found - the bundle changed, review the patch")
    js = js.replace(not_found, 'c.jsx(Yl,{path:"*",element:c.jsx(TN,{})})')

    js, n1 = re.subn(r"/__l5e/assets-v1/[a-f0-9\-]+/(testimonial_\d+\.jpg)",
                     r"media/testimonials/\1", js)
    js, n2 = re.subn(r'"/videos/', '"media/videos/', js)
    if n1 != 10 or n2 < 10:
        sys.exit("unexpected media reference count: testimonials=%d videos=%d" % (n1, n2))

    for term in ("السعر", "سعر", "جنيه", "2500", "FOR 3 DAYS"):
        if term in js:
            sys.exit("price term %r still present after patching" % term)

    print("js patched", before, "->", len(js))
    return js


def patch_html(html):
    html, n1 = re.subn(r"\n<style>\n\t#lovable-badge \{.*?</style>\n", "\n", html, flags=re.S)
    html, n2 = re.subn(r'<script defer src="/__l5e/events\.[^"]*"[^>]*></script>', "", html)
    html, n3 = re.subn(r'<aside\s+id="lovable-badge".*?</aside>\n', "", html, flags=re.S)
    html, n4 = re.subn(r"<script>\s*\n\t\(\(\) => \{.*?</script>\n", "", html, flags=re.S)
    if not all((n1, n2, n3, n4)):
        sys.exit("lovable badge markup not found - review the patch")
    html, n5 = re.subn(r'src="/assets/', 'src="assets/', html)
    html, n6 = re.subn(r'href="/assets/', 'href="assets/', html)
    if not (n5 and n6):
        sys.exit("bundle references not found in index.html")
    html, n7 = re.subn(r"https://anatomy-vision\.lovable\.app/og/anatomy-whatsapp-preview\.jpg",
                       SITE + "media/og/anatomy-whatsapp-preview.jpg", html)
    html, n8 = re.subn(r'content="https://anatomy-vision\.lovable\.app/"',
                       'content="' + SITE + '"', html)
    if not (n7 and n8):
        sys.exit("social preview tags not found in index.html")
    if "lovable" in html:
        sys.exit("lovable reference still present in index.html")
    return html


def main():
    index = fetch("/").decode("utf-8")
    bundle = re.search(r'src="(/assets/index-[^"]+\.js)"', index)
    stylesheet = re.search(r'href="(/assets/index-[^"]+\.css)"', index)
    if not bundle or not stylesheet:
        sys.exit("could not find the bundle references in the published page")
    bundle_path, css_path = bundle.group(1), stylesheet.group(1)

    write("index.html", patch_html(index))
    write("assets/" + os.path.basename(bundle_path),
          patch_js(fetch(bundle_path).decode("utf-8")))
    write("assets/" + os.path.basename(css_path), fetch(css_path))

    write("media/og/anatomy-whatsapp-preview.jpg", fetch("/og/anatomy-whatsapp-preview.jpg"))
    for n in range(1, 11):
        path = "/__l5e/assets-v1/%s/testimonial_%d.jpg" % (testimonial_hashes()[n], n)
        write("media/testimonials/testimonial_%d.jpg" % n, fetch(path))
    for name in ("video1", "video2", "video3", "video4", "video5", "video6",
                 "vp1", "vp2", "vp3", "vp4"):
        write("media/videos/%s.mp4" % name, fetch("/videos/%s.mp4" % name))

    write(".nojekyll", "\n")


def testimonial_hashes():
    """Lovable serves each testimonial from a content-addressed path; read the
    mapping straight out of the published bundle so the fetch stays correct."""
    js = fetch(re.search(r'src="(/assets/index-[^"]+\.js)"', fetch("/").decode("utf-8"))
               .group(1)).decode("utf-8")
    found = dict((int(m.group(2)), m.group(1)) for m in
                 re.finditer(r"/__l5e/assets-v1/([a-f0-9\-]+)/testimonial_(\d+)\.jpg", js))
    if len(found) != 10:
        sys.exit("expected 10 testimonial assets, found %d" % len(found))
    return found


if __name__ == "__main__":
    main()
