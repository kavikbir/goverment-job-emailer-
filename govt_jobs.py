import os, re, time, smtplib, requests
from bs4 import BeautifulSoup
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from datetime import datetime

# ─────────────────────────────────────────────
# CONFIG  — set via GitHub Secrets
# ─────────────────────────────────────────────
SENDER_EMAIL    = os.environ.get("SENDER_EMAIL", "you@gmail.com")
SENDER_PASSWORD = os.environ.get("SENDER_PASSWORD", "your_app_password")
RECIPIENT_EMAIL = os.environ.get("RECIPIENT_EMAIL", "you@gmail.com")
# ─────────────────────────────────────────────

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-IN,en;q=0.9",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

TODAY = datetime.now().strftime("%d %b %Y")

# ──────────────────────────────────────────────
# HELPERS
# ──────────────────────────────────────────────

def fetch(url, timeout=18):
    try:
        r = requests.get(url, headers=HEADERS, timeout=timeout)
        r.raise_for_status()
        return BeautifulSoup(r.text, "html.parser")
    except Exception as e:
        print(f"  [fetch error] {url} → {e}")
        return None

def clean(text):
    if not text:
        return "N/A"
    t = re.sub(r"\s+", " ", text).strip()
    return t or "N/A"

def detect_category(title):
    t = title.lower()
    if any(k in t for k in ["ssc","staff selection","chsl","cgl","mts","cpo","gd constable"]):
        return "SSC", "🏛️", "#1a5276"
    if any(k in t for k in ["railway","rrb","rlwys","rail","loco pilot","alp","ntpc","group d"]):
        return "Railway", "🚂", "#784212"
    if any(k in t for k in ["bank","ibps","sbi","rbi","nabard","lic","po","clerk","so "]):
        return "Bank", "🏦", "#1a7a4a"
    if any(k in t for k in ["army","navy","air force","nda","cds","soldier","agniveer",
                              "military","defence","coast guard","bsf","crpf","cisf","itbp","ssb","paramilitary"]):
        return "Defence", "⚔️", "#6e2f1a"
    if any(k in t for k in ["police","constable","si ","sub inspector"]):
        return "Police", "👮", "#1a3a6b"
    if any(k in t for k in ["upsc","ias","ips","ifs","civil services","ies","iss"]):
        return "UPSC", "🎯", "#4a235a"
    if any(k in t for k in ["psc","state public service","patwari","gram"]):
        return "State PSC", "📋", "#1b4f72"
    if any(k in t for k in ["psu","ongc","bhel","ntpc","gail","bpcl","hpcl","iocl","hal","drdo","isro"]):
        return "PSU/Govt Org", "🏭", "#1b6b4a"
    if any(k in t for k in ["teacher","teaching","tgt","pgt","prt","tet","ctet","kvs","nvs"]):
        return "Teaching", "📚", "#6b3a1b"
    if any(k in t for k in ["high court","district court","judiciary","judge"]):
        return "Judiciary", "⚖️", "#2c3e50"
    return "Other Govt", "📌", "#424949"

# ──────────────────────────────────────────────
# SCRAPER 1 — Sarkari Exam (best detail source)
# ──────────────────────────────────────────────

def scrape_sarkariexam():
    jobs = []
    print("  → Scraping SarkariExam.com …")
    soup = fetch("https://www.sarkariexam.com/latest-govt-jobs/")
    if not soup:
        return jobs

    for row in soup.select("table tr, div.job-box, div.content-box")[:30]:
        try:
            cols = row.select("td")
            if len(cols) < 3:
                continue
            title = clean(cols[0].get_text())
            if len(title) < 8:
                continue

            link_tag = cols[0].find("a") or row.find("a")
            link = link_tag["href"] if link_tag else ""
            if link and not link.startswith("http"):
                link = "https://www.sarkariexam.com" + link

            # Grab detail page for full info
            detail = {}
            if link:
                detail = _parse_sarkariexam_detail(link)

            cat, icon, color = detect_category(title)
            jobs.append({
                "title":      title,
                "source":     "SarkariExam",
                "category":   cat,
                "icon":       icon,
                "color":      color,
                "link":       link,
                "org":        detail.get("org", clean(cols[1].get_text()) if len(cols)>1 else "N/A"),
                "vacancies":  detail.get("vacancies", clean(cols[2].get_text()) if len(cols)>2 else "N/A"),
                "start_date": detail.get("start_date", "N/A"),
                "end_date":   detail.get("end_date", clean(cols[3].get_text()) if len(cols)>3 else "N/A"),
                "eligibility":detail.get("eligibility", "N/A"),
                "age_limit":  detail.get("age_limit", "N/A"),
                "salary":     detail.get("salary", "N/A"),
                "location":   detail.get("location", "All India"),
                "post":       detail.get("post", "N/A"),
                "fee":        detail.get("fee", "N/A"),
            })
            time.sleep(0.6)
        except Exception as e:
            print(f"    [row error] {e}")
    return jobs


def _parse_sarkariexam_detail(url):
    info = {}
    soup = fetch(url)
    if not soup:
        return info
    text = soup.get_text(" ", strip=True)

    # Helper: extract value after keyword
    def after(keywords, text, default="N/A"):
        for kw in keywords:
            m = re.search(rf"{re.escape(kw)}\s*[:\-–]?\s*(.{{3,120}}?)(?:\n|  |\|)", text, re.I)
            if m:
                val = m.group(1).strip()
                if val:
                    return val[:120]
        return default

    # Table-based extraction
    for table in soup.find_all("table"):
        rows = table.find_all("tr")
        for r in rows:
            cells = [clean(c.get_text()) for c in r.find_all(["td","th"])]
            if len(cells) < 2:
                continue
            key, val = cells[0].lower(), cells[1]
            if any(k in key for k in ["post name","post"]):
                info.setdefault("post", val)
            if any(k in key for k in ["total vacancy","total post","no. of post","vacancies"]):
                info.setdefault("vacancies", val)
            if any(k in key for k in ["start date","begin date","opening"]):
                info.setdefault("start_date", val)
            if any(k in key for k in ["last date","end date","closing"]):
                info.setdefault("end_date", val)
            if any(k in key for k in ["qualification","eligibility","education"]):
                info.setdefault("eligibility", val[:200])
            if any(k in key for k in ["age limit","age"]):
                info.setdefault("age_limit", val)
            if any(k in key for k in ["salary","pay scale","pay band","ctc"]):
                info.setdefault("salary", val)
            if any(k in key for k in ["organization","department","board","commission","company"]):
                info.setdefault("org", val)
            if any(k in key for k in ["location","state","place"]):
                info.setdefault("location", val)
            if any(k in key for k in ["fee","application fee","exam fee"]):
                info.setdefault("fee", val)

    # Fallback: regex on raw text
    if "eligibility" not in info:
        info["eligibility"] = after(
            ["Qualification","Educational Qualification","Education","Eligibility"], text)
    if "age_limit" not in info:
        info["age_limit"] = after(["Age Limit","Age","Maximum Age"], text)
    if "salary" not in info:
        info["salary"] = after(["Salary","Pay Scale","Pay Band","CTC","Stipend"], text)
    if "vacancies" not in info:
        info["vacancies"] = after(
            ["Total Vacancy","Total Post","No. of Post","Vacancies","Total Vacancies"], text)
    if "start_date" not in info:
        info["start_date"] = after(["Start Date","Starting Date","Begin Date","Online Start"], text)
    if "end_date" not in info:
        info["end_date"] = after(["Last Date","End Date","Closing Date","Final Date"], text)

    return info


# ──────────────────────────────────────────────
# SCRAPER 2 — FreshersWave
# ──────────────────────────────────────────────

def scrape_fresherswave():
    jobs = []
    print("  → Scraping FreshersWave.com …")
    soup = fetch("https://www.fresherswave.com/p/government-jobs.html")
    if not soup:
        return jobs

    for a in soup.select("h2 a, h3 a, .post-title a")[:20]:
        try:
            title = clean(a.get_text())
            if len(title) < 10:
                continue
            link = a.get("href","")
            if not link.startswith("http"):
                continue

            detail = _parse_generic_detail(link, "fresherswave.com")
            cat, icon, color = detect_category(title)
            jobs.append({
                "title":      title,
                "source":     "FreshersWave",
                "category":   cat, "icon": icon, "color": color,
                "link":       link,
                **detail,
            })
            time.sleep(0.7)
        except Exception as e:
            print(f"    [fw error] {e}")
    return jobs


# ──────────────────────────────────────────────
# SCRAPER 3 — Rojgar Result
# ──────────────────────────────────────────────

def scrape_rojgar_result():
    jobs = []
    print("  → Scraping RojgarResult.com …")
    soup = fetch("https://www.rojgarresult.com/latest-govt-jobs/")
    if not soup:
        return jobs

    for a in soup.select("div.post-title a, h2 a, h3 a, td a")[:20]:
        try:
            title = clean(a.get_text())
            if len(title) < 10 or "click" in title.lower():
                continue
            link = a.get("href","")
            if not link.startswith("http"):
                link = "https://www.rojgarresult.com" + link

            detail = _parse_generic_detail(link, "rojgarresult.com")
            cat, icon, color = detect_category(title)
            jobs.append({
                "title":      title,
                "source":     "RojgarResult",
                "category":   cat, "icon": icon, "color": color,
                "link":       link,
                **detail,
            })
            time.sleep(0.7)
        except Exception as e:
            print(f"    [rr error] {e}")
    return jobs


# ──────────────────────────────────────────────
# SCRAPER 4 — SarkariNaukriBlog
# ──────────────────────────────────────────────

def scrape_sarkarinaukri():
    jobs = []
    print("  → Scraping SarkariNaukriBlog.com …")
    soup = fetch("https://www.sarkarinaukriblog.com/")
    if not soup:
        return jobs

    for a in soup.select("h2.entry-title a, h3.entry-title a, .post-title a")[:20]:
        try:
            title = clean(a.get_text())
            if len(title) < 10:
                continue
            link = a.get("href","")
            if not link.startswith("http"):
                continue

            detail = _parse_generic_detail(link, "sarkarinaukriblog.com")
            cat, icon, color = detect_category(title)
            jobs.append({
                "title":      title,
                "source":     "SarkariNaukriBlog",
                "category":   cat, "icon": icon, "color": color,
                "link":       link,
                **detail,
            })
            time.sleep(0.7)
        except Exception as e:
            print(f"    [snb error] {e}")
    return jobs


# ──────────────────────────────────────────────
# SCRAPER 5 — GovtJobNews
# ──────────────────────────────────────────────

def scrape_govtjobnews():
    jobs = []
    print("  → Scraping GovtJobNews.in …")
    soup = fetch("https://www.govtjobnews.in/")
    if not soup:
        return jobs

    for a in soup.select("h2 a, h3 a, .entry-title a")[:20]:
        try:
            title = clean(a.get_text())
            if len(title) < 10:
                continue
            link = a.get("href","")
            if not link.startswith("http"):
                continue

            detail = _parse_generic_detail(link, "govtjobnews.in")
            cat, icon, color = detect_category(title)
            jobs.append({
                "title":      title,
                "source":     "GovtJobNews",
                "category":   cat, "icon": icon, "color": color,
                "link":       link,
                **detail,
            })
            time.sleep(0.7)
        except Exception as e:
            print(f"    [gjn error] {e}")
    return jobs


# ──────────────────────────────────────────────
# GENERIC DETAIL PAGE PARSER
# ──────────────────────────────────────────────

def _parse_generic_detail(url, site=""):
    defaults = {
        "org": "N/A", "vacancies": "N/A", "start_date": "N/A",
        "end_date": "N/A", "eligibility": "N/A", "age_limit": "N/A",
        "salary": "N/A", "location": "All India", "post": "N/A", "fee": "N/A",
    }
    soup = fetch(url)
    if not soup:
        return defaults

    info = dict(defaults)
    text = soup.get_text(" ", strip=True)

    # TABLE extraction — works on most blog-style job sites
    for table in soup.find_all("table"):
        for row in table.find_all("tr"):
            cells = [clean(c.get_text()) for c in row.find_all(["td","th"])]
            if len(cells) < 2:
                continue
            key = cells[0].lower()
            val = cells[1]
            if not val or val == "N/A":
                continue

            if any(k in key for k in ["post name","name of post","post"]):
                info["post"] = val[:150]
            if any(k in key for k in ["total vacancy","total post","no of post",
                                        "no. of post","number of post","vacancies","total vacancies"]):
                info["vacancies"] = val[:80]
            if any(k in key for k in ["start date","application begin","beginning date",
                                        "notification date","apply from","online start"]):
                info["start_date"] = val[:60]
            if any(k in key for k in ["last date","end date","closing date",
                                        "apply before","final date","submit last"]):
                info["end_date"] = val[:60]
            if any(k in key for k in ["qualification","educational","eligibility","education"]):
                info["eligibility"] = val[:250]
            if any(k in key for k in ["age limit","age","maximum age","minimum age"]):
                info["age_limit"] = val[:100]
            if any(k in key for k in ["salary","pay scale","pay band","pay matrix",
                                        "ctc","stipend","remuneration"]):
                info["salary"] = val[:120]
            if any(k in key for k in ["organization","department","ministry",
                                        "board","commission","authority"]):
                info["org"] = val[:120]
            if any(k in key for k in ["location","state","place","posting","job location"]):
                info["location"] = val[:100]
            if any(k in key for k in ["fee","application fee","exam fee","form fee"]):
                info["fee"] = val[:100]

    # REGEX fallback on full text when table gave nothing useful
    def regex_extract(patterns, text, field_len=150):
        for pat in patterns:
            m = re.search(pat, text, re.I)
            if m:
                val = m.group(1).strip()[:field_len]
                val = re.sub(r"\s+", " ", val)
                if len(val) > 2:
                    return val
        return "N/A"

    if info["vacancies"] == "N/A":
        info["vacancies"] = regex_extract([
            r"(?:total|no\.?\s*of)\s*(?:post|vacanc\w+)\s*[:\-–]\s*(\d[\d,\s/A-Za-z]+)",
            r"(\d{1,6})\s*(?:post|vacanc\w+|seat)",
        ], text, 60)

    if info["eligibility"] == "N/A":
        info["eligibility"] = regex_extract([
            r"(?:qualification|eligibility|educational)\s*[:\-–]\s*(.{10,250}?)(?:\.|Age|Salary|Last)",
            r"(?:10th|12th|Graduation|Graduate|Diploma|BE|B\.Tech|B\.Sc|MBA|LLB)\s*.{0,200}?(?=\s+Age|\s+Salary|\s+Last|\s+Apply)",
        ], text, 250)

    if info["age_limit"] == "N/A":
        info["age_limit"] = regex_extract([
            r"[Aa]ge\s*[Ll]imit\s*[:\-–]\s*(.{5,100}?)(?:\.|Salary|Qualification|Eligibility|Last|Fee|Note)",
            r"(\d{2}\s*[-–to]+\s*\d{2}\s*[Yy]ears?)",
            r"[Mm]inimum\s+[Aa]ge\s*[:\-–]\s*(\d{2})",
        ], text, 100)

    if info["salary"] == "N/A":
        info["salary"] = regex_extract([
            r"(?:[Ss]alary|[Pp]ay\s*[Ss]cale|[Pp]ay\s*[Bb]and|[Cc]TC|[Ss]tipend)\s*[:\-–]\s*(.{5,150}?)(?:\.|Age|Qualification|Last|Apply|Note|Fee)",
            r"[Rr]s\.?\s*[\d,]+\s*[-–/]\s*[\d,]+",
            r"[Ll]evel[\s-]\d+",
        ], text, 120)

    if info["start_date"] == "N/A":
        info["start_date"] = regex_extract([
            r"(?:[Ss]tart\s*[Dd]ate|[Aa]pplication\s*[Bb]egin|[Aa]pply\s*[Ff]rom|[Oo]nline\s*[Ss]tart)\s*[:\-–]\s*(.{5,60}?)(?:\n|Last|End|Closing|\|)",
        ], text, 60)

    if info["end_date"] == "N/A":
        info["end_date"] = regex_extract([
            r"(?:[Ll]ast\s*[Dd]ate|[Cc]losing\s*[Dd]ate|[Ee]nd\s*[Dd]ate|[Aa]pply\s*[Bb]efore)\s*[:\-–]\s*(.{5,60}?)(?:\n|\||\.|Note)",
        ], text, 60)

    if info["fee"] == "N/A":
        info["fee"] = regex_extract([
            r"(?:[Aa]pplication\s*[Ff]ee|[Ee]xam\s*[Ff]ee|[Ff]ee)\s*[:\-–]\s*(.{3,100}?)(?:\.|Age|\n|Note)",
            r"[Rr]s\.?\s*(\d+)\s*(?:for|/-)",
        ], text, 100)

    if info["org"] == "N/A":
        # Try to find org from heading
        h = soup.find(["h1","h2"])
        if h:
            info["org"] = clean(h.get_text())[:120]

    return info


# ──────────────────────────────────────────────
# AGGREGATOR
# ──────────────────────────────────────────────

def gather_jobs(limit=10):
    all_jobs = []

    scrapers = [
        scrape_sarkariexam,
        scrape_fresherswave,
        scrape_rojgar_result,
        scrape_sarkarinaukri,
        scrape_govtjobnews,
    ]

    for fn in scrapers:
        try:
            batch = fn()
            all_jobs.extend(batch)
            print(f"    → got {len(batch)} jobs")
        except Exception as e:
            print(f"  [scraper error] {fn.__name__}: {e}")
        if len(all_jobs) >= limit * 3:
            break
        time.sleep(1)

    # De-duplicate by title similarity
    seen, unique = set(), []
    for j in all_jobs:
        key = re.sub(r"\W+", "", j["title"].lower())[:40]
        if key not in seen:
            seen.add(key)
            unique.append(j)

    print(f"\nTotal unique jobs: {len(unique)} → trimming to {limit}")
    return unique[:limit]


# ──────────────────────────────────────────────
# HTML EMAIL
# ──────────────────────────────────────────────

def _row(label, value, highlight=False):
    if not value or value == "N/A":
        return ""
    bg = "#fef9e7" if highlight else "#ffffff"
    return f"""
    <tr>
      <td style="padding:7px 12px;font-size:12px;color:#666;
                 font-weight:600;width:38%;text-transform:uppercase;
                 letter-spacing:0.5px;background:{bg};
                 border-bottom:1px solid #f0f0f0;">{label}</td>
      <td style="padding:7px 12px;font-size:13px;color:#1a1a1a;
                 background:{bg};border-bottom:1px solid #f0f0f0;
                 line-height:1.5;">{value}</td>
    </tr>"""


def build_card(job, index):
    cat_badge = (
        f'<span style="display:inline-block;background:{job["color"]}22;'
        f'color:{job["color"]};padding:2px 10px;border-radius:20px;'
        f'font-size:11px;font-weight:700;letter-spacing:0.5px;">'
        f'{job["icon"]} {job["category"]}</span>'
    )

    rows = (
        _row("Organization / Board", job.get("org"))
        + _row("Post / Designation",  job.get("post"))
        + _row("Total Vacancies",     job.get("vacancies"), highlight=True)
        + _row("Application Start",   job.get("start_date"))
        + _row("Last Date to Apply",  job.get("end_date"),  highlight=True)
        + _row("Eligibility / Qualification", job.get("eligibility"))
        + _row("Age Limit",           job.get("age_limit"))
        + _row("Salary / Pay Scale",  job.get("salary"),    highlight=True)
        + _row("Job Location",        job.get("location"))
        + _row("Application Fee",     job.get("fee"))
        + _row("Source",              job.get("source"))
    )

    return f"""
    <div style="margin-bottom:24px;border-radius:10px;overflow:hidden;
                box-shadow:0 2px 8px rgba(0,0,0,0.08);background:#fff;">

      <!-- Card Header -->
      <div style="background:{job['color']};padding:14px 18px;">
        <div style="display:flex;align-items:center;gap:10px;margin-bottom:8px;">
          <span style="font-size:22px;">{job['icon']}</span>
          <span style="color:#fff;font-size:11px;opacity:0.8;font-weight:600;
                       letter-spacing:1px;text-transform:uppercase;">
            #{index} &nbsp;·&nbsp; {job['category']}
          </span>
        </div>
        <div style="color:#fff;font-size:17px;font-weight:700;
                    line-height:1.4;margin-bottom:6px;">
          {job['title']}
        </div>
        <div style="display:flex;gap:8px;flex-wrap:wrap;">
          {_quick_badge("📅 Apply by", job.get("end_date"))}
          {_quick_badge("👥 Vacancies", job.get("vacancies"))}
          {_quick_badge("💰 Salary", job.get("salary")[:30] if job.get("salary") not in ["N/A",""] else "")}
        </div>
      </div>

      <!-- Detail Table -->
      <table width="100%" cellpadding="0" cellspacing="0"
             style="border-collapse:collapse;">
        {rows}
      </table>

    </div>"""


def _quick_badge(label, value):
    if not value or value == "N/A":
        return ""
    return (
        f'<span style="background:rgba(255,255,255,0.18);color:#fff;'
        f'padding:3px 10px;border-radius:20px;font-size:11px;">'
        f'{label}: <b>{value[:40]}</b></span>'
    )


def build_email(jobs):
    today_full = datetime.now().strftime("%A, %d %B %Y")
    cards_html = "".join(build_card(j, i+1) for i, j in enumerate(jobs))

    cat_summary = {}
    for j in jobs:
        cat_summary[j["category"]] = cat_summary.get(j["category"], 0) + 1
    badge_html = "".join(
        f'<span style="display:inline-block;background:#1a3a6b;color:#fff;'
        f'padding:4px 12px;border-radius:20px;margin:3px;font-size:12px;">'
        f'{j["icon"]} {cat} ({n})</span>'
        for (cat, n), j in zip(cat_summary.items(),
                                [next(x for x in jobs if x["category"]==c)
                                 for c in cat_summary])
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width,initial-scale=1.0">
  <title>Daily Govt Jobs Digest – {today_full}</title>
</head>
<body style="margin:0;padding:0;background:#f0f4f8;
             font-family:'Segoe UI',Arial,sans-serif;">

  <!-- HEADER -->
  <table width="100%" cellpadding="0" cellspacing="0"
         style="background:linear-gradient(135deg,#0d3b7a 0%,#1a5276 100%);">
    <tr>
      <td align="center" style="padding:40px 20px 30px;">
        <div style="font-size:38px;margin-bottom:10px;">🇮🇳</div>
        <div style="color:#fff;font-size:28px;font-weight:800;letter-spacing:-0.5px;">
          Daily Government Jobs Digest
        </div>
        <div style="color:#a8c8ff;font-size:14px;margin-top:6px;">{today_full}</div>
        <div style="color:#cde4ff;font-size:13px;margin-top:10px;">
          Full details · No redirects · Apply directly
        </div>
        <div style="margin-top:16px;">{badge_html}</div>
      </td>
    </tr>
  </table>

  <!-- NOTICE BAR -->
  <table width="100%" cellpadding="0" cellspacing="0"
         style="background:#e8f4fd;border-bottom:1px solid #bee3f8;">
    <tr>
      <td align="center" style="padding:10px 20px;font-size:13px;color:#1a4a7a;">
        ℹ️ All details below are scraped from job portals.
        Always cross-verify dates on official websites before applying.
      </td>
    </tr>
  </table>

  <!-- CARDS BODY -->
  <table width="640" align="center" cellpadding="0" cellspacing="0"
         style="max-width:640px;margin:24px auto;">
    <tr>
      <td style="padding:0 12px;">
        {cards_html}
      </td>
    </tr>
  </table>

  <!-- FOOTER -->
  <table width="640" align="center" cellpadding="0" cellspacing="0"
         style="max-width:640px;margin:0 auto 30px;">
    <tr>
      <td style="background:#1a2e44;border-radius:10px;padding:20px 24px;
                 text-align:center;">
        <div style="color:#a8c8ff;font-size:12px;line-height:1.8;">
          Sources: SarkariExam · FreshersWave · RojgarResult ·
          SarkariNaukriBlog · GovtJobNews<br>
          Auto-generated daily at 7:00 AM IST via Python + GitHub Actions 🤖<br>
          <span style="color:#ff9999;">
            ⚠️ Always verify on official website before paying any fee
          </span>
        </div>
      </td>
    </tr>
  </table>

</body>
</html>"""


# ──────────────────────────────────────────────
# SEND
# ──────────────────────────────────────────────

def send_email(html):
    today = datetime.now().strftime("%d %b %Y")
    subject = f"🇮🇳 Govt Jobs Digest – Full Details | {today}"
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"]    = SENDER_EMAIL
    msg["To"]      = RECIPIENT_EMAIL
    msg.attach(MIMEText("Visit https://sarkariexam.com for jobs.", "plain"))
    msg.attach(MIMEText(html, "html"))
    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as s:
        s.login(SENDER_EMAIL, SENDER_PASSWORD)
        s.sendmail(SENDER_EMAIL, RECIPIENT_EMAIL, msg.as_string())
    print(f"✅ Email sent → {RECIPIENT_EMAIL}")


# ──────────────────────────────────────────────
# MAIN
# ──────────────────────────────────────────────

if __name__ == "__main__":
    print(f"\n{'='*55}")
    print(f"  Govt Jobs Deep Scraper — {datetime.now().strftime('%d %b %Y %H:%M')}")
    print(f"{'='*55}\n")

    jobs = gather_jobs(limit=10)

    if not jobs:
        print("No jobs found — check network / scraper targets.")
    else:
        html = build_email(jobs)

        # Optional: save preview locally
        with open("preview_email.html", "w", encoding="utf-8") as f:
            f.write(html)
        print("💾 Preview saved → preview_email.html")

        send_email(html)
