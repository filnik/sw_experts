#!/usr/bin/env python3
"""Read-only fact collector for the open-source-project audit.

Usage: os-audit.py <local repo path | owner/name>
Needs: python3 and an authenticated gh (set GH_CONFIG_DIR first if the token lives in another config).
Only GET requests and one GraphQL query are issued. Nothing is written anywhere.
Output is facts keyed by OS id; the judgement (missing, weak, overkill) is made against the playbook.
"""
import base64, datetime, json, os, re, statistics, subprocess, sys, urllib.request

target = sys.argv[1] if len(sys.argv) > 1 else "."
local = os.path.isdir(target)


def run(*cmd):
    return subprocess.run(cmd, capture_output=True, text=True, cwd=target if local else None)


def gh(path, *extra):
    r = subprocess.run(["gh", "api", path, *extra], capture_output=True, text=True)
    if r.returncode != 0:
        return None
    try:
        return json.loads(r.stdout)
    except ValueError:
        return r.stdout


if local:
    url = run("git", "remote", "get-url", "origin").stdout.strip()
    m = re.search(r"github\.com[:/]([^/]+/[^/.]+?)(?:\.git)?$", url)
    repo = m.group(1) if m else None
else:
    repo = target
if not repo:
    sys.exit("cannot resolve owner/name; pass it explicitly")
owner, name = repo.split("/")


def listing(sub=""):
    if local:
        p = os.path.join(target, sub)
        return sorted(os.listdir(p)) if os.path.isdir(p) else []
    j = gh(f"repos/{repo}/contents/{sub}".rstrip("/"))
    return [x["name"] for x in j] if isinstance(j, list) else []


def read(path):
    if local:
        p = os.path.join(target, path)
        return open(p, errors="replace").read() if os.path.isfile(p) else None
    j = gh(f"repos/{repo}/contents/{path}")
    if isinstance(j, dict) and "content" in j:
        return base64.b64decode(j["content"]).decode("utf8", "replace")
    return None


def first(*paths):
    for p in paths:
        t = read(p)
        if t is not None:
            return p, t
    return None, None


def out(k, v):
    print(f"{k}: {v}")


def hours(a, b):
    f = lambda s: datetime.datetime.fromisoformat(s.replace("Z", "+00:00"))
    return (f(b) - f(a)).total_seconds() / 3600


m = gh(f"repos/{repo}") or {}
branch = m.get("default_branch", "main")
root, ghdir, docs = listing(), listing(".github"), listing("docs")
print(f"# open-source audit of {repo} ({'local ' + os.path.abspath(target) if local else 'remote only'}), {datetime.date.today()}")

print("\n## Type hints (confirm by reading the repo)")
hints = []
sub = listing("app")
if any(x.endswith(".xcodeproj") or x == "Package.swift" for x in root + sub):
    hints.append("swift or xcode project")
if any(x.endswith(".c") or x in ("Makefile", "CMakeLists.txt") for x in root):
    hints.append("c or make project")
for f, h in [("Cargo.toml", "rust"), ("go.mod", "go"), ("package.json", "node"), ("pyproject.toml", "python"), ("setup.py", "python"), ("Gemfile", "ruby")]:
    if f in root:
        hints.append(h)
plists = [x for x in root + listing("app") if x.endswith("Info.plist")]
out("hints", ", ".join(hints) or "none")
out("info.plist at root or app/", plists or "none")
out("sparkle or appcast files", [x for x in root + listing("app") if re.search("appcast|sparkle", x, re.I)] or "none")
out("stars/forks/contributors-top10", f"{m.get('stargazers_count')}/{m.get('forks_count')}")
c = gh(f"repos/{repo}/contributors?per_page=10") or []
if isinstance(c, list) and c:
    tot = sum(x["contributions"] for x in c)
    acc = 0
    n = 0
    for x in c:
        acc += x["contributions"]
        n += 1
        if acc * 2 >= tot:
            break
    out("OS-44 contributor absence factor (top 10 by commits)", f"{n}; top contributor {c[0]['login']} has {round(100 * c[0]['contributions'] / tot)}% of the top 10")

print("\n## Files")
def present(label, *paths):
    hit = [p for p in paths if (os.path.exists(os.path.join(target, p)) if local else (p.split('/')[-1] in listing('/'.join(p.split('/')[:-1])) ))]
    out(label, hit[0] if hit else "MISSING")
    return hit[0] if hit else None
present("OS-01 LICENSE", "LICENSE", "LICENSE.md", "LICENSE.txt", "COPYING", "UNLICENSE")
out("OS-01 license detected by GitHub", (m.get("license") or {}).get("spdx_id"))
present("OS-02 README", "README.md", "README.rst", "README")
out("OS-02 docs/ files", docs or "none")
cp = present("OS-03 CONTRIBUTING", "CONTRIBUTING.md", ".github/CONTRIBUTING.md", "docs/CONTRIBUTING.md")
present("OS-04 CODE_OF_CONDUCT", "CODE_OF_CONDUCT.md", ".github/CODE_OF_CONDUCT.md", "docs/CODE_OF_CONDUCT.md")
sp, st = first("SECURITY.md", ".github/SECURITY.md", "docs/SECURITY.md")
out("OS-05 SECURITY.md", sp or "MISSING")
if st:
    out("OS-05 SECURITY.md covers", {k: bool(re.search(v, st, re.I)) for k, v in {"supported versions": "supported version|supported", "response time": r"\d+\s*(hour|day|business)|within", "private channel": "advisor|private|email|@|hackerone", "scope": "scope"}.items()})
present("OS-06/07 CHANGELOG", "CHANGELOG.md", "CHANGELOG", "CHANGES.md", "changelog.md", "HISTORY.md", "NEWS.md", "docs/CHANGELOG.md")
it = listing(".github/ISSUE_TEMPLATE")
out("OS-08 issue templates", it or "MISSING")
cfg = read(".github/ISSUE_TEMPLATE/config.yml")
if cfg is not None:
    out("OS-08 config.yml", f"blank_issues_enabled false: {bool(re.search(r'blank_issues_enabled:\s*false', cfg))}; contact_links: {'contact_links' in cfg}")
for f in it:
    if f.endswith((".yml", ".yaml")) and f != "config.yml":
        t = read(f".github/ISSUE_TEMPLATE/{f}") or ""
        out(f"OS-08 form {f}", f"name: {'name:' in t}, description: {bool(re.search(r'^description:', t, re.M))}, body: {'body:' in t}")
present("OS-09 PR template", ".github/PULL_REQUEST_TEMPLATE.md", ".github/pull_request_template.md", "PULL_REQUEST_TEMPLATE.md", "docs/pull_request_template.md")
present("OS-10 CODEOWNERS", ".github/CODEOWNERS", "CODEOWNERS", "docs/CODEOWNERS")
fp, ft = first(".github/FUNDING.yml")
out("OS-11 FUNDING.yml", (ft or "MISSING").strip().replace("\n", " | ")[:200])
present("OS-12 CITATION.cff", "CITATION.cff")
present("OS-13 GOVERNANCE or MAINTAINERS", "GOVERNANCE.md", "MAINTAINERS", "MAINTAINERS.md", "OWNERS", ".github/GOVERNANCE.md")
present("OS-14 SUPPORT", "SUPPORT.md", ".github/SUPPORT.md", "docs/SUPPORT.md")
present("OS-47 ACCESSIBILITY.md", "ACCESSIBILITY.md", ".github/ACCESSIBILITY.md")
present("OS-41 release runbook", "RELEASING.md", "docs/RELEASE.md", "docs/RELEASING.md", "RELEASE.md")
rs = [f".claude/skills/{d}/SKILL.md" for d in listing(".claude/skills") if "release" in d.lower() and "SKILL.md" in listing(f".claude/skills/{d}")]
out("OS-52 release skill", rs[0] if rs else "MISSING")
if rs:
    rt = read(rs[0]) or ""
    out("OS-52 release skill covers", {k: bool(re.search(v, rt, re.I)) for k, v in {"maintainer stop": "/approve|maintainer|stop", "after-publish checks": "sha-?256|shasum|checksum", "package manager": "cask|formula|brew", "update feed": "appcast|latest|livecheck"}.items()})
out("account-level defaults repo", "exists" if gh(f"repos/{owner}/.github") else "none")
rd = (read("README.md") or "")
out("OS-11 README donate badge or link", bool(re.search(r"donat|sponsor|paypal|ko-fi|buymeacoffee|liberapay|opencollective", rd, re.I)))
out("OS-45 README mentions", {k: bool(re.search(v, rd, re.I)) for k, v in {"privacy/telemetry": "privacy|telemetry|analytics|tracking", "homebrew": "brew install|brew tap", "update channel": "sparkle|check for updates|auto.?update", "gatekeeper/signing": "notariz|gatekeeper|signed"}.items()})
ct = (read(cp) or "") if cp else ""
out("OS-49 AI policy in CONTRIBUTING", bool(re.search(r"\bAI\b|LLM|Copilot|ChatGPT", ct)) or bool(re.search("AI_POLICY", " ".join(root + ghdir))))

print("\n## Repository settings (OS-15 to OS-25)")
out("OS-15 description", m.get("description"))
out("OS-15 homepage", m.get("homepage") or "MISSING")
out("OS-15 topics", m.get("topics") or "MISSING")
q = ('query($o:String!,$n:String!){repository(owner:$o,name:$n){usesCustomOpenGraphImage hasSponsorshipsEnabled '
     'fundingLinks{platform} isSecurityPolicyEnabled hasDiscussionsEnabled hasVulnerabilityAlertsEnabled '
     'codeOfConduct{name} gfi:labels(first:2,query:"good first issue"){nodes{name}} hw:labels(first:2,query:"help wanted"){nodes{name}} '
     'vulnerabilityAlerts(states:OPEN,first:1){totalCount} discussionCategories(first:1){totalCount}}}')
g = gh("graphql", "-f", f"query={q}", "-f", f"o={owner}", "-f", f"n={name}")
r = (g or {}).get("data", {}).get("repository") if isinstance(g, dict) else None
if r:
    out("OS-16 custom social preview", r["usesCustomOpenGraphImage"])
    out("OS-17 Discussions enabled", r["hasDiscussionsEnabled"])
    out("OS-18 labels good first issue / help wanted", f"{bool(r['gfi']['nodes'])} / {bool(r['hw']['nodes'])}")
    out("OS-11 Sponsor button (Sponsors enabled, links)", f"{r['hasSponsorshipsEnabled']}, {[x['platform'] for x in r['fundingLinks']]}")
    out("OS-05 GitHub sees a security policy", r["isSecurityPolicyEnabled"])
    out("OS-20 Dependabot alerts enabled (needs admin)", r["hasVulnerabilityAlertsEnabled"])
    out("OS-20 open Dependabot alerts", (r.get("vulnerabilityAlerts") or {}).get("totalCount"))
pv = gh(f"repos/{repo}/private-vulnerability-reporting")
out("OS-19 private vulnerability reporting", pv.get("enabled") if isinstance(pv, dict) else "unknown")
sa = m.get("security_and_analysis")
out("OS-22 secret scanning / push protection (needs admin to read)", {k: v.get("status") for k, v in sa.items()} if sa else "not visible with this token")
out("OS-21 dependabot config", [x for x in ghdir if "dependabot" in x.lower() or "renovate" in x.lower()] or [x for x in root if "renovate" in x.lower()] or "MISSING")
dbt = read(".github/dependabot.yml") or ""
if dbt:
    out("OS-21 ecosystems", sorted(set(re.findall(r"package-ecosystem:\s*[\"']?([\w-]+)", dbt))))
cs = gh(f"repos/{repo}/code-scanning/default-setup")
out("OS-23 code scanning default setup", cs.get("state") if isinstance(cs, dict) else "not visible")
ca = gh(f"repos/{repo}/code-scanning/analyses?per_page=1")
out("OS-23 latest code scanning analysis", (ca[0].get("created_at"), ca[0].get("tool", {}).get("name")) if isinstance(ca, list) and ca else "none")
b = gh(f"repos/{repo}/branches/{branch}")
out(f"OS-24 {branch} protected flag", b.get("protected") if isinstance(b, dict) else "unknown")
rules = gh(f"repos/{repo}/rules/branches/{branch}")
out(f"OS-24 rules applying to {branch}", sorted({x["type"] for x in rules}) if isinstance(rules, list) and rules else "none")
bp = gh(f"repos/{repo}/branches/{branch}/protection")
if isinstance(bp, dict):
    out("OS-24 classic protection", {"required_checks": (bp.get("required_status_checks") or {}).get("contexts"), "reviews": bool(bp.get("required_pull_request_reviews")), "enforce_admins": (bp.get("enforce_admins") or {}).get("enabled"), "force_push_allowed": (bp.get("allow_force_pushes") or {}).get("enabled")})
else:
    out("OS-24 classic protection", "none or not visible")
wp = gh(f"repos/{repo}/actions/permissions/workflow")
out("OS-27 default workflow token", wp.get("default_workflow_permissions") if isinstance(wp, dict) else "not visible")
cpf = gh(f"repos/{repo}/community/profile")
if isinstance(cpf, dict):
    out("OS-25 community profile health", f"{cpf.get('health_percentage')}% (a floor, not a goal; issue_template field is unreliable)")

print("\n## CI and supply chain (OS-26 to OS-37)")
wfs = [w for w in listing(".github/workflows") if w.endswith((".yml", ".yaml"))]
out("workflows", wfs or "none")
tot_ext = tot_pin = 0
mac_wfs, rerun_wfs = [], []
for w in wfs:
    t = read(f".github/workflows/{w}") or ""
    uses = [u for u in re.findall(r"uses:\s*([^\s#]+)", t) if not u.startswith(("./", "docker://"))]
    pins = [u for u in uses if re.search(r"@[0-9a-f]{40}$", u)]
    tot_ext += len(uses)
    tot_pin += len(pins)
    top_perm = bool(re.search(r"^permissions:", t, re.M))
    flags = [k for k, v in {"pull_request": "pull_request", "push": r"^\s*push:", "codeql": "codeql", "scorecard": "scorecard", "attest": "attest|slsa|cosign|sigstore", "notarize": "notarytool|notariz", "sbom": "sbom|cyclonedx|anchore", "stale": "actions/stale", "release": "release|tag"}.items() if re.search(v, t, re.I | re.M)]
    out(f"  {w}", f"top-level permissions block {top_perm}; external actions {len(uses)}, SHA-pinned {len(pins)}; mentions {flags}")
    if re.search(r"\bmacos-", t):
        mac_wfs.append(w)
    if re.search(r"workflow_run", t) and re.search(r"rerun", t, re.I):
        rerun_wfs.append(w)
    if re.search(r"pull_request_target", t):
        out(f"  {w} WARNING", "pull_request_target present (check for untrusted checkout, Scorecard Dangerous-Workflow)")
out("OS-28 actions pinned to SHA", f"{tot_pin}/{tot_ext}")
out("OS-53 workflows on macos- runners", mac_wfs or "none (not applicable)")
if mac_wfs:
    out("OS-53 workflow_run workflow that reruns", rerun_wfs or "MISSING")
try:
    with urllib.request.urlopen(f"https://api.securityscorecards.dev/projects/github.com/{repo}", timeout=20) as resp:
        sc = json.load(resp)
    out("OS-29 Scorecard (public API)", f"{sc.get('score')} on {sc.get('date')}; low checks: " + ", ".join(f"{c['name']}={c['score']}" for c in sc.get("checks", []) if 0 <= c["score"] < 5))
except Exception:
    out("OS-29 Scorecard (public API)", "no result (repo too small or not scanned)")

print("\n## Releases and distribution (OS-31 to OS-43)")
rel = gh(f"repos/{repo}/releases?per_page=10") or []
if rel:
    lr = rel[0]
    out("latest release", f"{lr['tag_name']} on {lr['published_at'][:10]}, prerelease {lr['prerelease']}, notes {'present' if (lr.get('body') or '').strip() else 'EMPTY'}")
    out("OS-31/32/33 latest assets", [a["name"] for a in lr["assets"]][:20])
    out("OS-37 latest release immutable", lr.get("immutable", "unknown"))
    if len(rel) > 1:
        ds = [datetime.datetime.fromisoformat(x["published_at"].replace("Z", "+00:00")) for x in rel if x.get("published_at")]
        out("OS-38 median days between last releases", statistics.median([(ds[i] - ds[i + 1]).days for i in range(len(ds) - 1)]))
    out("OS-06 releases with empty notes (of last 10)", sum(1 for x in rel if not (x.get("body") or "").strip()))
    out("OS-38 tags look like", [x["tag_name"] for x in rel[:4]])
else:
    out("releases", "none")
for kind in ("cask", "formula"):
    try:
        with urllib.request.urlopen(f"https://formulae.brew.sh/api/{kind}/{name.lower()}.json", timeout=15) as resp:
            d = json.load(resp)
        out(f"OS-39 homebrew-core/cask {kind} named {name.lower()}", f"v{d.get('version') or d.get('versions', {}).get('stable')}, deprecated {d.get('deprecated')}, disabled {d.get('disabled')}")
    except Exception:
        pass
tap = gh(f"repos/{owner}/homebrew-{name.lower()}") or gh(f"repos/{owner}/homebrew-tap")
out("OS-39 own Homebrew tap repo", tap.get("full_name") if isinstance(tap, dict) else "none found")
if isinstance(tap, dict):
    entries = {}
    for d in ("Formula", "Casks"):
        j = gh(f"repos/{tap['full_name']}/contents/{d}")
        entries[d] = [x["name"] for x in j] if isinstance(j, list) else []
    out(f"OS-39 tap entry for {name.lower()}", [f"{d}/{f}" for d, fs in entries.items() for f in fs if f == f"{name.lower()}.rb"] or f"none (tap has {entries})")
tags = gh(f"repos/{repo}/tags?per_page=1")
out("OS-39 latest tag (a formula needs one)", tags[0]["name"] if isinstance(tags, list) and tags else "none")

print("\n## Community (OS-42 to OS-44)")
iss = gh(f"repos/{repo}/issues?state=closed&per_page=30&sort=created&direction=desc") or []
iss = [i for i in iss if "pull_request" not in i][:12] if isinstance(iss, list) else []
ttf, ttc = [], []
for i in iss:
    ttc.append(hours(i["created_at"], i["closed_at"]))
    if i["comments"]:
        for cm in gh(f"repos/{repo}/issues/{i['number']}/comments?per_page=5") or []:
            if cm["user"]["login"] != i["user"]["login"] and cm["author_association"] in ("OWNER", "MEMBER", "COLLABORATOR"):
                ttf.append(hours(i["created_at"], cm["created_at"]))
                break
out("OS-42 sample", f"{len(iss)} recent closed issues; first maintainer reply seen on {len(ttf)}; median hours to first reply {round(statistics.median(ttf), 1) if ttf else 'n/a'}; median hours to close {round(statistics.median(ttc), 1) if ttc else 'n/a'}")
out("OS-42 open issues + PRs (API count)", m.get("open_issues_count"))
oi = gh(f"repos/{repo}/issues?state=open&per_page=1&sort=updated&direction=asc") or []
if isinstance(oi, list) and oi:
    out("OS-43 least recently updated open item", f"#{oi[0]['number']} updated {oi[0]['updated_at'][:10]}")
out("OS-43 stale automation", "yes" if any("stale" in w for w in wfs) or "stale.yml" in ghdir else "none found")
out("last push", (m.get("pushed_at") or "")[:10])
out("archived", m.get("archived"))

print("\n## Presentation (OS-50, OS-51)")
art = {"": root, ".github": ghdir, "docs": docs, **{d: listing(d) for d in ("docs/img", "docs/images", "assets", "img")}}
out("OS-50 icon or logo files", [f"{d}/{f}".lstrip("/") for d, fs in art.items() for f in fs if re.search(r"icon|logo", f, re.I)] or "none found")
out("OS-16/50 custom social preview", r["usesCustomOpenGraphImage"] if r else "unknown")
imgs = re.findall(r'<img[^>]*src="([^"]+)"|!\[[^\]]*\]\(([^)\s]+)', rd)
imgs = [a or b for a, b in imgs if not re.search(r"shields\.io|badge|/workflows/", a or b)]
out("OS-51 README images (no badges)", f"{len(imgs)}; first {imgs[0] if imgs else 'none'}")
out("OS-51 light/dark variants (<picture>, prefers-color-scheme, gh-*-mode-only)", bool(re.search(r"prefers-color-scheme|gh-(dark|light)-mode-only", rd)))
out("OS-51 image or screenshot files", [f"{d}/{f}".lstrip("/") for d, fs in art.items() for f in fs if re.search(r"\.(png|jpe?g|gif|svg|webp)$", f, re.I)][:12] or "none found")
