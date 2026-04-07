import os
import smtplib
import requests
from bs4 import BeautifulSoup
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from datetime import datetime
import json
import time
import re

# ─────────────────────────────────────────────
# CONFIG  ← put your Gmail & recipient here
# ─────────────────────────────────────────────
SENDER_EMAIL    = os.environ.get("SENDER_EMAIL", "your_gmail@gmail.com")
SENDER_PASSWORD = os.environ.get("SENDER_PASSWORD", "your_app_password")
RECIPIENT_EMAIL = os.environ.get("RECIPIENT_EMAIL", "your_email@gmail.com")
# ─────────────────────────────────────────────

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
}

CATEGORIES = {
    "SSC":     "🏛️",
    "Railway": "🚂",
    "Bank":    "🏦",
    "Defence": "⚔️",
    "Police":  "👮",
    "PSU":     "🏭",
    "State":   "📋",
    "UPSC":    "🎯",
    "Teaching":"📚",
    "Other":   "📌",
}

def category_icon(title: str) -> tuple[str, str]:
    t = title.lower()
    if any(k in t for k in ["ssc", "staff selection"]):        return "SSC",     CATEGORIES["SSC"]
    if any(k in t for k in ["railway", "rrb", "rail"]):        return "Railway", CATEGORIES["Railway"]
    if any(k in t for k in ["bank", "ibps", "sbi", "rbi"]):   return "Bank",    CATEGORIES["Bank"]
    if any(k in t for k in ["army", "navy", "air force",
                              "nda", "cds", "defence", "soldier",
                              "paramilitary","crpf","bsf","cisf","ssb"]):
                                                                return "Defence", CATEGORIES["Defence"]
    if any(k in t for k in ["police", "constable"]):           return "Police",  CATEGORIES["Police"]
    if any(k in t for k in ["psu","ongc","bhel","ntpc",
                              "bpcl","hpcl","iocl"]):           return "PSU",     CATEGORIES["PSU"]
    if any(k in t for k in ["upsc","ias","ips","ifs"]):        return "UPSC",    CATEGORIES["UPSC"]
    if any(k in t for k in ["teacher","teaching","tgt","pgt",
                              "tet","ctet"]):                   return "Teaching",CATEGORIES["Teaching"]
    if any(k in t for k in ["state","psc","patwari","gram"]):  return "State",   CATEGORIES["State"]
    return "Other", CATEGORIES["Other"]


# ──────────────────────────────────────────────────────────────────
# SCRAPERS
# ──────────────────────────────────────────────────────────────────

def scrape_sarkari_result():
    """Scrape latest jobs from SarkariResult."""
    jobs = []
    try:
        url = "https://www.sarkariresult.com/"
        r = requests.get(url, headers=HEADERS, timeout=15)
        soup = BeautifulSoup(r.text, "html.parser")

        # Latest jobs section
        for tag in soup.select("div#LatestJob li a, div.LatestJob li a")[:20]:
            title = tag.get_text(strip=True)
            link  = tag.get("href", "#")
            if not link.startswith("http"):
                link = "https://www.sarkariresult.com" + link
            if title:
                cat, icon = category_icon(title)
                jobs.append({
                    "title":    title,
                    "link":     link,
                    "source":   "Sarkari Result",
                    "category": cat,
                    "icon":     icon,
                    "date":     datetime.now().strftime("%d %b %Y"),
                    "details":  "Click link for full details, eligibility & dates.",
                })
    except Exception as e:
        print(f"[SarkariResult] Error: {e}")
    return jobs


def scrape_freshersworld():
    """Scrape govt jobs from Freshersworld."""
    jobs = []
    try:
        url = "https://www.freshersworld.com/government-jobs"
        r = requests.get(url, headers=HEADERS, timeout=15)
        soup = BeautifulSoup(r.text, "html.parser")
        for card in soup.select("div.job-container, div.job-detail")[:15]:
            title_tag = card.select_one("h3 a, h2 a, .job-title a")
            if not title_tag:
                continue
            title = title_tag.get_text(strip=True)
            link  = title_tag.get("href", "#")
            if not link.startswith("http"):
                link = "https://www.freshersworld.com" + link
            cat, icon = category_icon(title)
            jobs.append({
                "title":    title,
                "link":     link,
                "source":   "Freshersworld",
                "category": cat,
                "icon":     icon,
                "date":     datetime.now().strftime("%d %b %Y"),
                "details":  "Click link for full details, eligibility & dates.",
            })
    except Exception as e:
        print(f"[Freshersworld] Error: {e}")
    return jobs


def scrape_employment_news():
    """Scrape from Employment News API."""
    jobs = []
    try:
        url = "https://www.employmentnews.gov.in/NewMain/Home"
        r = requests.get(url, headers=HEADERS, timeout=15)
        soup = BeautifulSoup(r.text, "html.parser")
        for a in soup.select("a.dropdown-item, div.jobs-list a, table a")[:20]:
            title = a.get_text(strip=True)
            link  = a.get("href","#")
            if len(title) < 10:
                continue
            if not link.startswith("http"):
                link = "https://www.employmentnews.gov.in" + link
            cat, icon = category_icon(title)
            jobs.append({
                "title":    title,
                "link":     link,
                "source":   "Employment News",
                "category": cat,
                "icon":     icon,
                "date":     datetime.now().strftime("%d %b %Y"),
                "details":  "Click link for full details, eligibility & dates.",
            })
    except Exception as e:
        print(f"[EmploymentNews] Error: {e}")
    return jobs


def scrape_naukri_govt():
    """Scrape from Naukri government jobs section."""
    jobs = []
    try:
        url = "https://www.naukri.com/government-jobs"
        r = requests.get(url, headers=HEADERS, timeout=15)
        soup = BeautifulSoup(r.text, "html.parser")
        for card in soup.select("article.jobTuple, div.job-tuple")[:15]:
            title_tag = card.select_one("a.title, .jobtitle")
            if not title_tag:
                continue
            title = title_tag.get_text(strip=True)
            link  = title_tag.get("href","#")
            if not link.startswith("http"):
                link = "https://www.naukri.com" + link
            cat, icon = category_icon(title)
            jobs.append({
                "title":    title,
                "link":     link,
                "source":   "Naukri.com",
                "category": cat,
                "icon":     icon,
                "date":     datetime.now().strftime("%d %b %Y"),
                "details":  "Click link for full details, eligibility & dates.",
            })
    except Exception as e:
        print(f"[Naukri] Error: {e}")
    return jobs


# ──────────────────────────────────────────────────────────────────
# FALLBACK – curated known active portals (always works)
# ──────────────────────────────────────────────────────────────────
CURATED_PORTALS = [
    ("SSC",     "🏛️", "SSC Recruitment 2025 – Various Posts",
     "https://ssc.nic.in", "Staff Selection Commission – CHSL, CGL, MTS, GD, CPO etc."),
    ("Railway", "🚂", "RRB NTPC / Group D / ALP Recruitment 2025",
     "https://www.rrbcdg.gov.in", "Railway Recruitment Board – NTPC, Group D, ALP, JE posts."),
    ("Bank",    "🏦", "IBPS PO / Clerk / SO Recruitment 2025",
     "https://www.ibps.in", "Institute of Banking Personnel Selection – PO, Clerk, RRB, SO."),
    ("Bank",    "🏦", "SBI PO / Clerk / Specialist Officer 2025",
     "https://sbi.co.in/careers", "State Bank of India – PO, Clerk, SO, Junior Associate recruitment."),
    ("Defence", "⚔️", "Indian Army Open Rally / Technical Recruitment 2025",
     "https://joinindianarmy.nic.in", "Army – Soldier GD, Technical, Clerk, NA, Tradesman recruitment."),
    ("Defence", "⚔️", "UPSC CDS / NDA Recruitment 2025",
     "https://upsc.gov.in", "UPSC – NDA, CDS, CAPF, IES examinations notification."),
    ("Police",  "👮", "SSC GD Constable / CRPF / BSF / CISF 2025",
     "https://ssc.nic.in", "Paramilitary – CRPF, BSF, CISF, ITBP, SSB constable recruitment."),
    ("PSU",     "🏭", "ONGC / BHEL / NTPC / GAIL Graduate Apprentice 2025",
     "https://ongcindia.com", "PSU Giants – Graduate Apprentice, Junior Engineer, Manager posts."),
    ("UPSC",    "🎯", "UPSC Civil Services / IFS / ISS Examination 2025",
     "https://upsc.gov.in", "UPSC – IAS, IPS, IFS, IRS and Group A/B central services."),
    ("Teaching","📚", "KVS / NVS / DSSSB Teacher Recruitment 2025",
     "https://kvsangathan.nic.in", "KVS/NVS – TGT, PGT, PRT teachers & non-teaching staff recruitment."),
]


def get_curated_jobs():
    today = datetime.now().strftime("%d %b %Y")
    return [
        {
            "title":    title,
            "link":     link,
            "source":   "Official Portal",
            "category": cat,
            "icon":     icon,
            "date":     today,
            "details":  details,
        }
        for cat, icon, title, link, details in CURATED_PORTALS
    ]


# ──────────────────────────────────────────────────────────────────
# AGGREGATOR
# ──────────────────────────────────────────────────────────────────

def get_top_jobs(limit: int = 10) -> list[dict]:
    all_jobs: list[dict] = []

    print("Scraping Sarkari Result…")
    all_jobs.extend(scrape_sarkari_result());  time.sleep(1)

    print("Scraping Employment News…")
    all_jobs.extend(scrape_employment_news()); time.sleep(1)

    print("Scraping Freshersworld…")
    all_jobs.extend(scrape_freshersworld());   time.sleep(1)

    print("Scraping Naukri Govt…")
    all_jobs.extend(scrape_naukri_govt());     time.sleep(1)

    # de-duplicate by title
    seen, unique = set(), []
    for j in all_jobs:
        key = j["title"].lower()[:50]
        if key not in seen:
            seen.add(key)
            unique.append(j)

    # If scrapers got < limit results, pad with curated entries
    if len(unique) < limit:
        for j in get_curated_jobs():
            key = j["title"].lower()[:50]
            if key not in seen:
                seen.add(key)
                unique.append(j)

    print(f"Total unique jobs collected: {len(unique)}")
    return unique[:limit]


# ──────────────────────────────────────────────────────────────────
# HTML EMAIL BUILDER
# ──────────────────────────────────────────────────────────────────

def build_html_email(jobs: list[dict]) -> str:
    today = datetime.now().strftime("%A, %d %B %Y")

    # category summary
    cat_count: dict[str, int] = {}
    for j in jobs:
        cat_count[j["category"]] = cat_count.get(j["category"], 0) + 1
    badges = "".join(
        f'<span style="display:inline-block;background:#1e3a5f;color:#fff;'
        f'padding:4px 12px;border-radius:20px;margin:3px;font-size:12px;">'
        f'{CATEGORIES.get(c,"📌")} {c} ({n})</span>'
        for c, n in cat_count.items()
    )

    cards = ""
    for i, job in enumerate(jobs, 1):
        cards += f"""
        <tr>
          <td style="padding:16px 20px;border-bottom:1px solid #e8edf3;">
            <table width="100%" cellpadding="0" cellspacing="0">
              <tr>
                <td width="36" valign="top"
                    style="font-size:24px;padding-right:12px;">{job['icon']}</td>
                <td valign="top">
                  <div style="font-size:11px;color:#888;text-transform:uppercase;
                              letter-spacing:1px;margin-bottom:4px;">
                    #{i} &nbsp;·&nbsp; {job['category']}
                    &nbsp;·&nbsp; {job['source']}
                    &nbsp;·&nbsp; {job['date']}
                  </div>
                  <div style="font-size:16px;font-weight:700;color:#1a2e44;
                              margin-bottom:6px;line-height:1.4;">
                    {job['title']}
                  </div>
                  <div style="font-size:13px;color:#555;margin-bottom:10px;">
                    {job['details']}
                  </div>
                  <a href="{job['link']}"
                     style="display:inline-block;background:#0c59cf;color:#fff;
                            padding:7px 18px;border-radius:6px;text-decoration:none;
                            font-size:13px;font-weight:600;">
                    View & Apply →
                  </a>
                </td>
              </tr>
            </table>
          </td>
        </tr>"""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width,initial-scale=1.0">
  <title>Daily Govt Jobs Digest – {today}</title>
</head>
<body style="margin:0;padding:0;background:#f0f4f8;font-family:'Segoe UI',Arial,sans-serif;">

  <!-- HEADER -->
  <table width="100%" cellpadding="0" cellspacing="0" style="background:#0c59cf;">
    <tr>
      <td align="center" style="padding:36px 20px 28px;">
        <div style="font-size:32px;margin-bottom:8px;">🇮🇳</div>
        <div style="color:#fff;font-size:26px;font-weight:800;letter-spacing:-0.5px;">
          Daily Govt Jobs Digest
        </div>
        <div style="color:#a8c8ff;font-size:14px;margin-top:6px;">{today}</div>
        <div style="margin-top:14px;color:#cde4ff;font-size:13px;">
          SSC &nbsp;·&nbsp; Railways &nbsp;·&nbsp; Banks &nbsp;·&nbsp;
          Defence &nbsp;·&nbsp; Police &nbsp;·&nbsp; PSU &nbsp;·&nbsp;
          UPSC &nbsp;·&nbsp; State Govts
        </div>
      </td>
    </tr>
  </table>

  <!-- SUMMARY BADGES -->
  <table width="100%" cellpadding="0" cellspacing="0" style="background:#1a3a6b;">
    <tr>
      <td align="center" style="padding:14px 20px;">
        {badges}
      </td>
    </tr>
  </table>

  <!-- BODY -->
  <table width="600" align="center" cellpadding="0" cellspacing="0"
         style="max-width:600px;background:#fff;border-radius:0 0 12px 12px;
                box-shadow:0 4px 24px rgba(0,0,0,.10);margin:0 auto;">

    <!-- INTRO -->
    <tr>
      <td style="padding:22px 24px 8px;">
        <p style="margin:0;font-size:15px;color:#444;line-height:1.6;">
          Here are today's <strong>Top {len(jobs)} Government Job Notifications</strong>
          across all sectors. Apply before deadlines close!
        </p>
      </td>
    </tr>

    <!-- JOB CARDS -->
    {cards}

    <!-- QUICK LINKS -->
    <tr>
      <td style="padding:24px 24px 8px;">
        <div style="font-size:13px;font-weight:700;color:#0c59cf;
                    text-transform:uppercase;letter-spacing:1px;margin-bottom:12px;">
          🔗 Official Job Portals
        </div>
        <table cellpadding="0" cellspacing="0" width="100%">
          <tr>
            <td style="padding:3px 0;">
              {''.join(
              f'<a href="{url}" style="display:inline-block;background:#eef4ff;color:#0c59cf;'
              f'padding:5px 12px;border-radius:20px;font-size:12px;text-decoration:none;'
              f'margin:3px;font-weight:600;">{label}</a>'
              for label, url in [
                  ("SSC",   "https://ssc.nic.in"),
                  ("IBPS",  "https://ibps.in"),
                  ("RRB",   "https://indianrailways.gov.in"),
                  ("UPSC",  "https://upsc.gov.in"),
                  ("NCS",   "https://www.ncs.gov.in"),
                  ("SarkariResult", "https://sarkariresult.com"),
                  ("Employment News","https://employmentnews.gov.in"),
              ]
          )}
            </td>
          </tr>
        </table>
      </td>
    </tr>

    <!-- FOOTER -->
    <tr>
      <td style="padding:20px 24px;background:#f8fafd;border-radius:0 0 12px 12px;
                 text-align:center;border-top:1px solid #e5eaf3;">
        <p style="margin:0;font-size:12px;color:#999;">
          This digest is auto-generated daily. Always verify details on official websites.<br>
          Powered by Python + GitHub Actions &nbsp;🤖
        </p>
      </td>
    </tr>

  </table>
  <div style="height:30px;"></div>
</body>
</html>"""


# ──────────────────────────────────────────────────────────────────
# EMAIL SENDER
# ──────────────────────────────────────────────────────────────────

def send_email(html: str, job_count: int):
    today = datetime.now().strftime("%d %b %Y")
    subject = f"🇮🇳 Daily Govt Jobs Digest – Top {job_count} Jobs | {today}"

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"]    = SENDER_EMAIL
    msg["To"]      = RECIPIENT_EMAIL

    # Plain text fallback
    plain = (
        f"Daily Govt Jobs Digest – {today}\n"
        "Visit https://sarkariresult.com for latest jobs.\n"
    )
    msg.attach(MIMEText(plain, "plain"))
    msg.attach(MIMEText(html,  "html"))

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(SENDER_EMAIL, SENDER_PASSWORD)
        server.sendmail(SENDER_EMAIL, RECIPIENT_EMAIL, msg.as_string())
    print(f"✅ Email sent to {RECIPIENT_EMAIL}")


# ──────────────────────────────────────────────────────────────────
# MAIN
# ──────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print(f"\n{'='*50}")
    print(f"  Govt Jobs Emailer – {datetime.now().strftime('%d %b %Y %H:%M')}")
    print(f"{'='*50}\n")

    jobs = get_top_jobs(limit=10)
    print(f"\nFinal jobs to email: {len(jobs)}\n")

    html = build_html_email(jobs)
    send_email(html, len(jobs))
