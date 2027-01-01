#!/usr/bin/env python3
"""Static site builder for Verso Alto Youth Sports.
Every page is written to <route>/index.html so URLs look like  domain.com/sports/soccer/
All internal links are written as relative paths, so the site works both on
GitHub Pages (sjtwp.github.io/verso-alto-youth-sports/) and on the real domain."""
import os, re, json, html, shutil, datetime, sys
ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ROOT, 'src')
ARGS = [a for a in sys.argv[1:] if not a.startswith('--')]
SINGLE = '--single' in sys.argv   # one index.html with #hash routes (use until the domain is connected)
OUT = ARGS[0] if ARGS else os.path.join(ROOT, 'dist')
SITE = 'https://www.versoaltoyouthsports.com'   # canonical domain (used by separate-pages mode)
PREVIEW_URL = 'https://sjtwp.github.io/verso-alto-youth-sports'  # where the one-file site lives until the domain is connected
PORTAL_STYLE = "/* Always-visible family portal button. */\n.portal-cta{display:inline-flex;align-items:center;justify-content:center;gap:.35rem;min-height:44px;flex-shrink:0;padding:.55rem .9rem;border-radius:999px;background:#fff;color:#102343;border:2px solid #fff;font-size:.88rem;font-weight:800;white-space:nowrap;text-decoration:none;box-shadow:0 3px 14px #0002;transition:background .2s,color .2s,transform .2s}\n.portal-cta:hover{background:#dfeaf6;transform:translateY(-1px)}\n.portal-cta:focus-visible,.portal-menu-cta:focus-visible{outline:3px solid #9ec9ff;outline-offset:4px}\n.portal-menu-cta{display:block;margin:0 0 .65rem;background:white!important;color:#102343!important}\n@media(min-width:1271px){header .nav{gap:.65rem}header .tabs{gap:.1rem}header .tabs>a,header .tabs .dd>a{padding-inline:.68rem}header .header-brand{width:205px}header .cta-mini{padding-inline:.9rem}}\n@media(max-width:1270px){header .portal-cta{margin-left:auto}header .burger{flex-shrink:0}}\n@media(max-width:600px){header .nav{gap:.5rem}header .header-brand{width:clamp(104px,35vw,166px)}header .portal-cta{padding:.5rem .65rem;font-size:.78rem;gap:.2rem}header .burger{width:42px;height:44px;flex-shrink:0}}\n"
FORM = 'https://docs.google.com/forms/d/1PZcpAY_OP1VVB4GeXCgl2Py-XU9SOIxdt931PGv9zgM/viewform'
sys.path.insert(0, SRC)
from cities import REGIONS
from articles1 import ARTICLES as A1
from articles2 import ARTICLES as A2
ARTICLES = A1 + A2  # Featured editorial order
ARTICLE_REDIRECTS = {'/blog/what-verso-l-alto-means/': '/blog/welcome-to-verso-alto-youth-sports/',
 '/blog/arizona-heat-safety-for-youth-sports/': '/blog/what-to-expect-first-season-ages-3-4/',
 '/blog/best-age-to-start-soccer/': '/blog/what-to-expect-first-season-ages-3-4/',
 '/blog/what-to-pack-for-saturday-soccer/': '/blog/what-to-expect-first-season-ages-3-4/',
 '/blog/sun-safety-for-kids-in-arizona/': '/blog/what-to-expect-first-season-ages-3-4/',
 '/blog/recreational-vs-club-soccer-phoenix/': '/blog/building-character-through-youth-sports/',
 '/blog/monsoon-season-outdoor-sports-safety/': '/blog/what-to-expect-first-season-ages-3-4/',
 '/blog/concussion-awareness-for-parents/': '/policies/concussion/',
 '/blog/healthy-game-day-snacks/': '/blog/what-to-expect-first-season-ages-3-4/',
 '/blog/sideline-etiquette-for-parents/': '/blog/building-character-through-youth-sports/',
 '/blog/why-we-dont-hold-tryouts/': '/blog/building-character-through-youth-sports/',
 '/blog/benefits-of-multi-sport-kids/': '/sports/',
 '/blog/faith-at-home-after-the-game/': '/blog/building-character-through-youth-sports/',
 '/blog/choosing-soccer-cleats-and-shin-guards/': '/blog/what-to-expect-first-season-ages-3-4/'}
CITIES = [dict(c, region=rid, region_name=rname) for rid, rname, _, cs in REGIONS for c in cs]
CITY_SLUGS = {re.sub(r'[^a-z0-9]+', '-', c['name'].lower()).strip('-') for c in CITIES}

def rd(n): return open(os.path.join(SRC, n), encoding='utf-8').read()
def slug(s): return re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')

ROUTES = {
 'home': '/', 'sports': '/sports/', 'soccer': '/sports/soccer/', 'baseball': '/sports/baseball/',
 'basketball': '/sports/basketball/', 'football': '/sports/flag-football/', 'about': '/about/',
 'service-area': '/service-area/', 'blog': '/blog/', 'faq': '/faq/', 'policies': '/policies/',
 'privacy': '/policies/privacy/', 'refund': '/policies/refund/', 'waiver': '/policies/waiver/',
 'concussion': '/policies/concussion/', 'child-protection': '/policies/child-protection/',
 'support': '/support/', 'contact': '/contact/',
}
POL = json.loads(rd('policies.json'))
STRIPE = dict(
 once='https://donate.stripe.com/9B69ATgpV8Vx0FYeTD4AU00',
 friends='https://donate.stripe.com/14A5kD0qX0p188q4eZ4AU01',
 family='https://buy.stripe.com/5kQ5kD6PlfjV2O69zj4AU02',
 partner='https://buy.stripe.com/14A5kD7Tpc7Jagy9zj4AU03')

# ---------------------------------------------------------------- helpers
def rel(frm, to):
    """relative URL from page dir `frm` to site path `to` (may include ?query / #hash)."""
    m = re.match(r'([^?#]*)(.*)', to); path, tail = m.group(1), m.group(2)
    r = os.path.relpath(path or '/', frm)
    r = './' if r == '.' else r + '/'
    if path.startswith('/assets/') or path.endswith(('.xml', '.txt', '.css', '.js')):
        r = r.rstrip('/')
    return r + tail

def city_links(h):
    return re.sub(r'@/service-area/#([a-z0-9-]+)', lambda m: f'@/service-area/{m.group(1)}/' if m.group(1) in CITY_SLUGS else m.group(0), h)

def resolve(htmltext, frm):
    htmltext = city_links(htmltext).replace('@' + '/sports/football/', '@' + ROUTES['football'])
    return re.sub(r'(href|src)="@(/[^"]*)"', lambda m: f'{m.group(1)}="{rel(frm, m.group(2))}"', htmltext)

def conv_hash_links(h):
    """convert old single-page  <a href="#key" data-link [data-topic=X]>  to  @/route/"""
    def fix(m):
        tag = m.group(0)
        if 'data-link' not in tag: return tag
        key = re.search(r'href="#([a-z-]+)"', tag)
        topic = re.search(r'data-topic="([^"]+)"', tag)
        if key:
            dest = ROUTES[key.group(1)]
            if topic: dest += '?topic=' + topic.group(1)
            tag = tag.replace(key.group(0), f'href="@{dest}"')
        tag = re.sub(r'\s*data-link', '', tag); tag = re.sub(r'\s*data-topic="[^"]*"', '', tag)
        return tag
    return re.sub(r'<a\b[^>]*>', fix, h)

def sec(name): return conv_hash_links(rd(f'sec_{name}.html'))
def esc(s): return html.escape(s, quote=True)
def fmt_date(d): return datetime.date.fromisoformat(d).strftime('%B %-d, %Y')
ARROW = '<svg><use href="#arrow"/></svg>'
CHEV = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path d="M6 9l6 6 6-6"/></svg>'

SPORTS = [
 dict(key='soccer', name='Soccer', icon='ball', status='Spring 2027', live=True, desc='Co-ed recreational soccer for ages 3–8 in the East Valley. Six weeks of Saturday-morning fun. No tryouts.'),
 dict(key='baseball', name='Baseball', icon='baseball', status='Coming soon', desc='Hitting, throwing, catching, and running the bases — with faith and fun at the core.'),
 dict(key='basketball', name='Basketball', icon='basketball', status='Coming soon', desc='Dribbling, passing, shooting, and teamwork on the court. Details to be announced.'),
 dict(key='football', name='Flag Football', icon='football', status='Coming soon', desc='Non-contact flag football: throwing, catching, running routes, and teamwork. Details to be announced.'),
]
def sport_cards():
    return ''.join(f'''<a class="sport {s['key']} reveal" style="transition-delay:{i*.1:.1f}s" href="@{ROUTES[s['key']]}">
    <svg class="art" viewBox="0 0 100 100" aria-hidden="true"><use href="#{s['icon']}"/></svg>
    <span class="status {'live' if s.get('live') else ''}">{'● ' if s.get('live') else ''}{s['status']}</span>
    <h3>{s['name']}</h3><p>{s['desc']}</p>
    <span class="go">{'See the details' if s.get('live') else 'Learn more'} {ARROW}</span></a>''' for i, s in enumerate(SPORTS))

TAG_ICON = {'News': 'ball', 'Faith': 'baseball', 'Safety': 'ball', 'Soccer': 'ball', 'Families': 'ball', 'Sports': 'football', 'Community': 'basketball'}
def post_card(a, i=0):
    ic = TAG_ICON.get(a['tag'], 'ball')
    vb = '0 0 1680 1085' if ic == 'logo' else '0 0 100 100'
    return f'''<a class="post-card reveal" style="transition-delay:{(i%3)*.08:.2f}s" data-tag="{a['tag']}" href="@/blog/{a['slug']}/">
  <div class="post-art t-{a['tag']}"><svg class="big" viewBox="{vb}" aria-hidden="true"><use href="#{ic}"/></svg><span class="tagpill">{a['tag']}</span></div>
  <div class="post-body"><time datetime="{a['modified']}">Updated {fmt_date(a['modified'])}</time><h3>{esc(a['title'])}</h3><p>{esc(a['desc'])}</p><span class="more">Read article →</span></div></a>'''

def phero(eyebrow, title_html, lead, crumbs=None, extra='', bg=None, orb='var(--gold)'):
    c = ''
    if crumbs:
        parts = []
        for label, href in crumbs:
            parts.append(f'<a href="@{href}">{label}</a>' if href else f'<span>{label}</span>')
        c = '<nav class="crumbs" aria-label="Breadcrumb">' + '<span class="sep">/</span>'.join(parts) + '</nav>'
    style = f' style="background:{bg}"' if bg else ''
    return f'''<section class="phero"{style}>
    <div class="orb" style="width:400px;height:400px;background:{orb};right:-100px;top:60px"></div>
    <div class="wrap" style="position:relative">{c}
      <span class="eyebrow">{eyebrow}</span>
      <h1 class="display">{title_html}</h1>
      {f'<p>{lead}</p>' if lead else ''}{extra}
    </div>
  </section>'''

# ---------------------------------------------------------------- chrome
def nav(section, current):
    def t(key, label):
        return f'<a href="@{ROUTES[key]}" data-tab class="{"active" if section == key else ""}">{label}</a>'
    def dd(key, label, items):
        return f'<div class="dd">{t(key, label)}<div class="dd-menu">{items}</div></div>'
    sport_items = ''.join(f'<a href="@{ROUTES[s["key"]]}"><svg><use href="#{s["icon"]}"/></svg><span>{s["name"]}<small class="{"live" if s.get("live") else ""}">{s["status"]}</small></span></a>' for s in SPORTS) + f'<hr/><a class="plain" href="@/sports/">All sports →</a>'
    about_items = f'<a class="plain" href="@/about/">About us</a><a class="plain" href="@/blog/">News &amp; Resources</a>'
    faq_items = f'<a class="plain" href="@/faq/">FAQ</a><a class="plain" href="@/policies/">Policies &amp; Forms</a><a class="plain" href="@/policies/privacy/">Privacy Policy</a><a class="plain" href="@/policies/refund/">Refund Policy</a>'
    sup_items = f'<a class="plain" href="@/support/#give-once">One-time gift</a><a class="plain" href="@/support/#monthly">Monthly giving</a><a class="plain" href="@/support/#sponsors">Sponsors</a><a class="plain" href="@/support/#other-ways">Other ways to help</a>'
    desktop = f'''<nav class="tabs" id="tabs" aria-label="Main"><span class="pill"></span>
      {t('home','Home')}{dd('sports','Sports',sport_items)}{dd('about','About',about_items)}{t('blog','News &amp; Resources')}{dd('faq','FAQ',faq_items)}{dd('support','Support',sup_items)}{t('contact','Contact')}
    </nav>'''
    def mi(key, label):
        return f'<div class="mm-item"><a href="@{ROUTES[key]}" class="{"active" if section == key else ""}">{label}</a></div>'
    def mg(key, label, links):
        sub = ''.join(f'<a href="@{href}" class="{"active" if href == current else ""}">{inner}</a>' for href, inner in links)
        cur = ' current' if section == key else ''
        return f'''<div class="mm-group{cur}"><div class="mm-row"><a href="@{ROUTES[key]}">{label}</a><button class="mm-toggle" aria-expanded="false" aria-label="Show {label} pages">{CHEV}</button></div>
      <div class="mm-sub"><div>{sub}</div></div></div>'''
    sports_links = [('/sports/', '<span>All sports</span>')] + [(ROUTES[s['key']], f'<svg><use href="#{s["icon"]}"/></svg><span>{s["name"]}</span><small class="{"live" if s.get("live") else ""}">{s["status"]}</small>') for s in SPORTS]
    mobile = f'''<nav id="mobileMenu" aria-label="Mobile">
  <a class="mm-cta portal-menu-cta" href="https://myversoalto.versoaltoyouthsports.com/">Parent Portal · My Verso Alto ↗</a>
  {mi('home','Home')}
  {mg('sports','Sports',sports_links)}
  {mg('about','About',[('/about/','About us'),('/blog/','News &amp; Resources')])}
  {mi('blog','News &amp; Resources')}
  {mg('faq','FAQ',[('/faq/','FAQ'),('/policies/','Policies &amp; Forms'),('/policies/privacy/','Privacy Policy'),('/policies/refund/','Refund Policy')])}
  {mg('support','Support',[('/support/','Ways to give'),('/support/#give-once','One-time gift'),('/support/#monthly','Monthly giving'),('/support/#sponsors','Sponsors')])}
  {mi('contact','Contact')}
  <a class="mm-cta interest" data-soccer-registration href="{FORM}" target="_blank" rel="noopener">Join the Interest List →</a>
</nav>'''
    return desktop, mobile

WORDMARK = '<img src="@/assets/branding/verso-alto-wordmark.png?v=transparent-logo" width="752" height="159" alt="" />'
HEADER_WORDMARK = '<img src="@/assets/branding/verso-alto-header.png" width="752" height="159" alt="" />'
SOCIAL_IMAGE = '/assets/branding/verso-alto-social.png?v=navy-on-white'

def footer():
    return f'''<footer>
  <svg class="fmtn" viewBox="0 0 1440 120" preserveAspectRatio="none" aria-hidden="true"><path fill="#12264a" d="M0 120V70l160-50 140 40 180-60 160 70 200-60 160 50 180-40 260 60v40z"/></svg>
  <div class="fbody">
    <div class="wrap fgrid">
      <div>
        <a href="@/" class="brand footer-brand" aria-label="Verso Alto Youth Sports home">{WORDMARK}</a>
        <p style="color:var(--muted);margin-top:1.2rem;max-width:360px">A Christ-centered, nonprofit youth sports league serving families in Gilbert, Mesa, Chandler, Queen Creek and across Arizona's East Valley. Faith · Community · Sports. To the Heights!</p>
        <div style="display:flex;gap:20px;flex-wrap:wrap;margin-top:16px;color:white"><a style="color:inherit;text-decoration:underline;text-underline-offset:4px;font-weight:700" href="https://www.instagram.com/verso_alto_youth_sports/" target="_blank" rel="noopener noreferrer">Instagram ↗</a><a style="color:inherit;text-decoration:underline;text-underline-offset:4px;font-weight:700" href="https://www.facebook.com/profile.php?id=61597165126596" target="_blank" rel="noopener noreferrer">Facebook ↗</a></div>
      </div>
      <div><h4>Explore</h4><ul><li><a href="@/">Home</a></li><li><a href="@/about/">About</a></li><li><a href="@/blog/">News &amp; Resources</a></li><li><a href="@/faq/">FAQ</a></li><li><a href="@/support/">Support</a></li><li><a href="@/contact/">Contact</a></li></ul></div>
      <div><h4>Sports</h4><ul><li><a href="@/sports/soccer/">Youth Soccer</a></li><li><a href="@/sports/baseball/">Baseball (coming soon)</a></li><li><a href="@/sports/basketball/">Basketball (coming soon)</a></li><li><a href="@/sports/flag-football/">Flag Football (coming soon)</a></li><li><a class="interest" data-soccer-registration href="{FORM}" target="_blank" rel="noopener">Interest Form</a></li></ul></div>
      <div><h4>Serving</h4><ul><li><a href="@/service-area/">Areas We Serve</a></li></ul></div>
      <div><h4>Families</h4><ul><li><a href="https://myversoalto.versoaltoyouthsports.com/">My Verso Alto Parent Portal</a></li><li><a href="@/policies/">Policies &amp; Forms</a></li><li><a href="@/policies/privacy/">Privacy Policy</a></li><li><a href="@/policies/refund/">Refund Policy</a></li><li><a href="mailto:info@versoaltoyouthsports.com">Email us</a></li><li><a href="tel:+14804930639">(480) 493-0639</a></li></ul></div>
    </div>
    <div class="wrap"><div class="fbig">Verso l'Alto</div>
      <div class="fbottom"><span>© <span id="yr"></span> Verso Alto Youth Sports, Inc. · Arizona 501(c)(3) nonprofit · East Valley, AZ</span><a href="@/policies/privacy/">Privacy Policy</a></div>
    </div>
  </div>
</footer>'''

ORG_LD = {
 "@context": "https://schema.org", "@type": "SportsOrganization", "name": "Verso Alto Youth Sports, Inc.",
 "alternateName": "Verso Alto Youth Sports", "url": SITE + "/",
 "logo": SITE + "/assets/branding/verso-alto-icon.png", "email": "info@versoaltoyouthsports.com",
 "telephone": "+1-480-493-0639", "sport": ["Soccer", "Baseball", "Basketball", "Flag Football"],
 "description": "Christ-centered, nonprofit youth sports league for kids in Arizona's East Valley — Gilbert, Mesa, Chandler, Queen Creek and beyond.",
 "address": {"@type": "PostalAddress", "addressLocality": "Gilbert", "addressRegion": "AZ", "addressCountry": "US"},
 "areaServed": [{"@type": "City", "name": c['name'] + ", AZ"} for c in CITIES] + [{"@type": "AdministrativeArea", "name": "Maricopa County, Arizona"}],
 "nonprofitStatus": "Nonprofit501c3",
}

PAGES = []
WEBSITE_LD = {"@context": "https://schema.org", "@type": "WebSite", "name": "Verso Alto Youth Sports", "alternateName": "Verso Alto", "inLanguage": "en-US"}
def page(path, title, desc, body, section, ld=None, home=False):
    PAGES.append(dict(path=path, title=title, desc=desc, body=body, section=section, ld=ld, home=home))


# Public website analytics. Only the separately configured public GA4 property is used.
PUBLIC_ANALYTICS = r'''
<script>
(() => {
  'use strict';
  // Deliberately never load GA on the registration vendor, checkout or parent portal.
  if (location.protocol !== 'https:' || !['www.versoaltoyouthsports.com','versoaltoyouthsports.com'].includes(location.hostname)) return;
  const id = 'G-GPXT7MHKEM', key = 'vays_analytics_choice_v1';
  const disabled = 'ga-disable-' + id;
  const privacySignal = navigator.globalPrivacyControl === true || navigator.doNotTrack === '1';
  let choice = '', started = false;
  try { choice = localStorage.getItem(key) || ''; } catch (_) {}
  if (privacySignal) { window[disabled] = true; return; }
  function save(value) { choice = value; try { localStorage.setItem(key, value); } catch (_) {} }
  // Canonical page path, no untrusted query string, hash, form values, user ID or account identifiers.
  const canonical = document.querySelector('link[rel="canonical"]');
  const pageLocation = canonical ? new URL(canonical.href).origin + new URL(canonical.href).pathname : location.origin + location.pathname;
  let referrer = '';
  try { if (document.referrer) referrer = new URL(document.referrer).origin + '/'; } catch (_) {}
  const qs = new URLSearchParams(location.search);
  const source = (qs.get('utm_source') || '').toLowerCase();
  const medium = (qs.get('utm_medium') || '').toLowerCase();
  const knownSources = ['google','bing','facebook','instagram','email','newsletter','qr','chatgpt','parish'];
  const knownMedia = ['organic','social','email','cpc','paid_search','referral','qr','print'];
  function start() {
    if (started || choice !== 'yes') return;
    started = true;
    window[disabled] = false;
    window.dataLayer = window.dataLayer || [];
    window.gtag = function() { window.dataLayer.push(arguments); };
    const g = window.gtag;
    g('consent','default',{analytics_storage:'denied',ad_storage:'denied',ad_user_data:'denied',ad_personalization:'denied'});
    g('consent','update',{analytics_storage:'granted',ad_storage:'denied',ad_user_data:'denied',ad_personalization:'denied'});
    g('js',new Date());
    const config = {send_page_view:false,allow_google_signals:false,allow_ad_personalization_signals:false,
      cookie_domain:location.hostname,cookie_flags:'SameSite=Lax;Secure',cookie_expires:7776000,
      page_location:pageLocation,page_referrer:referrer};
    if (knownSources.includes(source)) config.campaign_source = source;
    if (knownMedia.includes(medium)) config.campaign_medium = medium;
    g('config',id,config);
    g('event','page_view',{send_to:id,page_location:pageLocation,page_referrer:referrer});
    const script = document.createElement('script');
    script.async = true;
    script.referrerPolicy = 'no-referrer';
    script.src = 'https://www.googletagmanager.com/gtag/js?id=' + id;
    document.head.append(script);
  }
  const banner = document.createElement('section');
  banner.setAttribute('aria-label','Optional website analytics');
  banner.hidden = true;
  banner.style.cssText = 'position:fixed;z-index:125;bottom:12px;left:12px;right:12px;max-width:630px;margin:auto;background:#12264a;border:1px solid #a7b2c3;border-radius:14px;padding:12px 15px;box-shadow:0 6px 24px #0005;color:#fff;font:inherit;font-size:.88rem;text-align:left';
  banner.innerHTML = '<p style="margin:0 0 8px">Allow optional analytics to help us understand website visits and link clicks? Your registration and portal access work either way. <a href="@/policies/privacy/" style="text-decoration:underline">Privacy policy</a></p><div style="display:flex;flex-wrap:wrap;gap:8px"><button type="button" data-choice="yes" style="background:#fff;color:#12264a;padding:7px 14px;border-radius:8px;font-weight:700;min-height:44px">Allow analytics</button><button type="button" data-choice="no" style="background:#12264a;color:#fff;border:1px solid #a7b2c3;padding:7px 14px;border-radius:8px;font-weight:700;min-height:44px">No thanks</button></div>';
  document.body.append(banner);
  function stop() {
    window[disabled] = true;
    if (started && typeof window.gtag === 'function') window.gtag('consent','update',{analytics_storage:'denied',ad_storage:'denied',ad_user_data:'denied',ad_personalization:'denied'});
    for (const name of ['_ga','_ga_' + id.slice(2)]) {
      document.cookie = name + '=; Max-Age=0; Path=/; Secure; SameSite=Lax';
      document.cookie = name + '=; Max-Age=0; Path=/; Domain=' + location.hostname + '; Secure; SameSite=Lax';
    }
  }
  banner.addEventListener('click', e => {
    const b = e.target.closest('button[data-choice]');
    if (!b) return;
    const prev = choice; save(b.dataset.choice); banner.hidden = true;
    if (choice === 'yes') { 
      if (started && prev !== 'yes') { window[disabled] = false; window.gtag('consent','update',{analytics_storage:'granted',ad_storage:'denied',ad_user_data:'denied',ad_personalization:'denied'}); }
      else start();
    } else stop();
  });
  const settings = document.createElement('button');
  settings.type = 'button'; settings.textContent = 'Analytics preferences';
  settings.style.cssText = 'font:inherit;color:inherit;text-decoration:underline;cursor:pointer;min-height:44px';
  settings.addEventListener('click', () => { banner.hidden = !banner.hidden; if (!banner.hidden) banner.querySelector('button').focus(); });
  (document.querySelector('.fbottom') || document.body).append(settings);
  if (choice === 'yes') start();
  else if (choice === 'no') window[disabled] = true;
  else banner.hidden = false;
  document.addEventListener('click', e => {
    if (!started || choice !== 'yes' || window[disabled] || typeof window.gtag !== 'function') return;
    const a = e.target.closest && e.target.closest('a[href]');
    if (!a) return;
    let u;
    try { u = new URL(a.href, location.href); } catch (_) { return; }
    if (u.protocol !== 'https:') return;
    let event = '';
    if (u.hostname === 'forms.fillout.com' && u.pathname.replace(/\/+$/,'') === '/t/osyju2Cwhzus') event = 'registration_click';
    else if (u.hostname === 'donate.stripe.com') event = 'donation_click';
    else if (u.hostname === 'myversoalto.versoaltoyouthsports.com') event = 'portal_click';
    else if (['www.versoaltoyouthsports.com','versoaltoyouthsports.com'].includes(u.hostname) && u.pathname.replace(/\/+$/,'') === '/support') event = 'support_page_click';
    if (event) window.gtag('event',event,{send_to:id,page_location:pageLocation,page_referrer:referrer});
  },true);
})();
</script>'''

def render(p):
    path = p['path']
    desktop, mobile = nav(p['section'], path)
    full_title = p['title'] if p['home'] else f"{p['title']} | Verso Alto Youth Sports"
    lds = [ORG_LD] + ([p['ld']] if p['ld'] else [])
    ld_html = ''.join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>' for x in lds)
    redirect = ''
    if p['home']:
        legacy_routes = {p['path'].strip('/'): p['path'] for p in PAGES if p['path'] != '/'}
        legacy_routes.update({k: v for k, v in ROUTES.items() if k != 'home'})
        legacy_routes['sports/football'] = ROUTES['football']
        legacy_routes.update({old.strip('/'): new for old, new in ARTICLE_REDIRECTS.items()})
        mapping = json.dumps({k: rel('/', v) for k, v in legacy_routes.items()})
        redirect = r"""<script>
(() => {
  const fragment = location.hash.slice(1);
  const queryStart = fragment.indexOf('?');
  let route = (queryStart === -1 ? fragment : fragment.slice(0, queryStart)).replace(/^\/+|\/+$/g, '');
  const query = queryStart === -1 ? location.search : fragment.slice(queryStart);
  const routes = """ + mapping + """;
  let anchor = '';
  while (route && !Object.hasOwn(routes, route)) {
    const slash = route.lastIndexOf('/');
    if (slash < 0) return;
    anchor = route.slice(slash + 1) + (anchor ? '/' + anchor : '');
    route = route.slice(0, slash);
  }
  if (route) location.replace(routes[route] + query + (anchor ? '#' + anchor : ''));
})();
</script>"""
    doc = f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>{esc(full_title)}</title>
<meta name="description" content="{esc(p['desc'])}" />
<link rel="canonical" href="{SITE}{path}" />
<meta property="og:type" content="{'article' if path.startswith('/blog/') and path != '/blog/' else 'website'}" />
<meta property="og:site_name" content="Verso Alto Youth Sports" />
<meta property="og:title" content="{esc(full_title)}" />
<meta property="og:description" content="{esc(p['desc'])}" />
<meta property="og:url" content="{SITE}{path}" />
<meta property="og:image" content="{SITE}{SOCIAL_IMAGE}" />
<meta property="og:image:width" content="1200" />
<meta property="og:image:height" content="630" />
<meta property="og:image:alt" content="Verso Alto Youth Sports logo" />
<meta name="twitter:card" content="summary_large_image" />
<meta name="twitter:image" content="{SITE}{SOCIAL_IMAGE}" />
<meta name="geo.region" content="US-AZ" /><meta name="geo.placename" content="Gilbert, Arizona" />
<meta name="theme-color" content="#0a1a36" />
{redirect}
<link rel="preconnect" href="https://fonts.googleapis.com" />
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
<link href="https://fonts.googleapis.com/css2?family=Anton&family=Inter:wght@300;400;500;600;700;800&family=Cormorant+Garamond:ital,wght@1,500;1,600&display=swap" rel="stylesheet" />
{rd('favicon.html').strip()}
<link rel="stylesheet" href="@/assets/site.css?v=portal-cta" />
{ld_html}
</head>
<body>
{rd('defs.html')}
<div id="progress"></div>
<canvas id="confetti" aria-hidden="true"></canvas>
<div id="wipe" aria-hidden="true"><i></i><i></i><i></i><i></i><i></i></div>
<div class="toast" id="toast" role="status"></div>
<header id="hdr">
  <div class="wrap nav">
    <a href="@/" class="brand header-brand" aria-label="Verso Alto Youth Sports home">{HEADER_WORDMARK}</a>
    {desktop}
    <a class="cta-mini interest" data-soccer-registration href="{FORM}" target="_blank" rel="noopener">Interest Form →</a>
    <a class="portal-cta" href="https://myversoalto.versoaltoyouthsports.com/" aria-label="My Verso Alto Parent Portal">Parent Portal <span aria-hidden="true">↗</span></a>
    <button class="burger" id="burger" aria-label="Menu" aria-expanded="false"><span></span><span></span><span></span></button>
  </div>
</header>
{mobile}
<main>
{p['body']}
</main>
{footer()}
<script src="@/assets/site.js"></script>
</body>
</html>'''
    if p['home']:
        doc = doc.replace('</head>', '''<style>
#heroContent .badge:has(.soccer-clock){flex-wrap:wrap;justify-content:center;max-width:100%;border-radius:1.2rem;padding:.6rem .9rem;gap:.45rem .65rem;white-space:normal;background:rgba(10,26,54,.86)}
.soccer-clock{display:flex;justify-content:center;flex-basis:100%;font:700 clamp(18px,4vw,23px)/1.1 Inter,sans-serif;font-variant-numeric:tabular-nums;color:white;letter-spacing:0;text-align:center}
.soccer-clock span{min-width:0;width:clamp(51px,15vw,77px)}
.soccer-clock span+span{border-left:1px solid #ffffff40}
.soccer-clock small{display:block;margin-top:4px;font-size:9px;letter-spacing:.09em;text-transform:uppercase;color:#d9e4f4}
#heroContent .badge a{color:white;text-decoration:underline;text-underline-offset:3px}
</style></head>''', 1)
        doc = doc.replace('</body>', '''<script>
(() => {
  const badge = document.querySelector('#heroContent .badge');
  if (!badge) return;
  const start = Date.parse('2027-01-01T00:00:00-07:00');
  const end = Date.parse('2027-03-02T00:00:00-07:00');
  const url = 'https://forms.fillout.com/t/osyju2Cwhzus';
  const clock = document.createElement('div');
  clock.className = 'soccer-clock';
  clock.setAttribute('role','timer');
  clock.setAttribute('aria-label','Time until soccer registration opens in Arizona');
  const digits = ['Days','Hours','Minutes','Seconds'].map(label => {
    const cell = document.createElement('span');
    const number = document.createTextNode('');
    const unit = document.createElement('small');
    unit.textContent = label;
    cell.append(number,unit);
    clock.append(cell);
    return number;
  });
  function tick() {
    const now = Date.now();
    if (now >= start) {
      if (now >= end) {
        badge.innerHTML = '<em>SPRING SOCCER</em> <strong>Registration closed</strong>';
        return;
      }
      badge.innerHTML = '<em>SPRING SOCCER</em> <a href="https://forms.fillout.com/t/osyju2Cwhzus">Register now →</a>';
      return;
    }
    if (!clock.isConnected) badge.append(clock);
    const s = Math.ceil((start-now)/1000);
    [Math.floor(s/86400),Math.floor(s/3600)%24,Math.floor(s/60)%60,s%60].forEach((v,i) => {
      const value = String(v).padStart(2,'0');
      if (digits[i].data !== value) digits[i].data = value;
    });
    setTimeout(tick,1000-now%1000);
  }
  tick();
})();
</script></body>''', 1)
    doc = doc.replace('</body>', '''<script>
/* Pure date logic plus browser adapter. Arizona is UTC-7 year round. */
(function(root,factory){
  const api=factory();
  if(typeof module==='object'&&module.exports)module.exports=api;
  else root.VAYSRegistration=api;
})(typeof globalThis!=='undefined'?globalThis:this,function(){
  const start=Date.parse('2027-01-01T00:00:00-07:00');
  const priceChange=Date.parse('2027-01-25T00:00:00-07:00');
  const end=Date.parse('2027-03-02T00:00:00-07:00');
  const url='https://forms.fillout.com/t/osyju2Cwhzus';
  function state(now){return now<start?'prelaunch':now<end?'open':'closed'}
  function price(now){return now<priceChange?100:120}
  function apply(doc,now){
    const current=state(now);
    doc.querySelectorAll('[data-soccer-registration]').forEach(a=>{
      if(!a.dataset.originalHref){a.dataset.originalHref=a.getAttribute('href');a.dataset.originalHtml=a.innerHTML;}
      if(current==='open'){a.href=url;a.textContent='Register for Soccer →';}
      else {a.href=a.dataset.originalHref;a.innerHTML=a.dataset.originalHtml;}
    });
    doc.querySelectorAll('[data-soccer-status]').forEach(el=>{
      el.textContent=current==='prelaunch'?'Registration opens January 1, 2027':current==='open'?'Registration open • $'+price(now)+' per child':'Spring registration closed';
    });
    doc.querySelectorAll('[data-soccer-message]').forEach(el=>{
      el.textContent=current==='prelaunch'?'Spring 2027 soccer registration opens January 1, 2027. Join the interest list for updates.':current==='open'?'Spring 2027 soccer registration is open through March 1.':'Spring 2027 soccer registration has closed. Join the interest list for future updates.';
    });
  }
  return {state,price,apply,start,end,priceChange,url};
});

(function(){
  let last='';
  function tick(){
    const now=Date.now(), api=VAYSRegistration, key=api.state(now)+':'+api.price(now);
    if(key!==last){ api.apply(document,now); last=key; }
    // Preserve the existing countdown layout; after opening, update its badge on close even in a long-lived browser tab.
    const badge=document.querySelector('#heroContent .badge');
    if(badge&&api.state(now)==='open'&&!badge.textContent.includes('Register now')) badge.innerHTML='<em>SPRING SOCCER</em> <a href="https://forms.fillout.com/t/osyju2Cwhzus">Register now →</a>';
    if(badge&&api.state(now)==='closed'&&!badge.textContent.includes('Registration closed')) badge.innerHTML='<em>SPRING SOCCER</em> <strong>Registration closed</strong>';
  }
  tick();setInterval(tick,1000);document.addEventListener('visibilitychange',tick);window.addEventListener('pageshow',tick);
})();

</script></body>''', 1)
    doc = doc.replace('</body>', PUBLIC_ANALYTICS + '</body>', 1)
    return resolve(doc, path)

# ---------------------------------------------------------------- pages
INTEREST_BTN = lambda cls='btn btn-gold', label='Join the Interest List': f'<a class="{cls} interest" data-soccer-registration href="{FORM}" target="_blank" rel="noopener">{label} {ARROW}</a>'

# HOME
home = sec('home').replace('<div class="sports-grid" data-sportcards></div>', f'<div class="sports-grid">{sport_cards()}</div>')
home = home.replace('<p>A Christ-centered youth sports program built to help foster growth in faith, build community, and strive for greatness.</p>',
 '<p>Rooted in Catholic tradition and guided by Christian values, our East Valley youth sports league welcomes families of all faiths and backgrounds.</p>', 1)

latest = ''.join(post_card(a, i) for i, a in enumerate(ARTICLES[:3]))
home_extra = f'''
  <section class="sec" style="padding-top:0">
    <div class="wrap">
      <div class="sec-head center reveal">
        <span class="eyebrow" style="justify-content:center">Serving the East Valley</span>
        <h2 class="display">Close to <span class="grad">home</span></h2>
        <p>Spring 2027 soccer runs April 3–May 15 at McQueen Park, with games on Saturdays from 8:00 a.m. to 11:30 a.m. The season includes six game weeks and one weather makeup Saturday. <a href="@/sports/soccer/">See soccer and registration details</a>.</p>
      </div>
    </div>
  </section>
  <section class="sec" style="padding-top:0">
    <div class="wrap">
      <div class="sec-head reveal"><span class="eyebrow">News &amp; Resources</span><h2 class="display">Tips for Arizona <span class="grad">sports families</span></h2><p>Our story, Arizona ESA guidance and practical information for soccer families.</p></div>
      <div class="posts">{latest}</div>
      <p class="note reveal"><a href="@/blog/" style="color:var(--gold);font-weight:800">Explore News &amp; Resources →</a></p>
    </div>
  </section>
'''
home_extra += '''<section id="social" class="sec" style="scroll-margin-top:100px;padding-top:0">
<div class="wrap"><div class="sec-head center"><span class="eyebrow" style="justify-content:center">Verso Alto Youth Sports</span><h2 class="display">Follow <span class="grad">the season</span></h2><p>Find registration reminders, league news and game day updates.</p></div>
<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,340px),1fr));gap:20px;max-width:1040px;margin:auto;align-items:start">
<div style="background:#12264a;color:white;border-radius:18px;overflow:hidden;text-align:center;padding:22px 0 0"><div style="font-size:1.35rem"><a style="color:inherit;text-decoration:underline;text-underline-offset:4px;font-weight:700" href="https://www.instagram.com/verso_alto_youth_sports/" target="_blank" rel="noopener noreferrer">Instagram ↗</a></div><div style="color:#dbe6fa;margin:6px 0 16px;overflow-wrap:anywhere">@verso_alto_youth_sports</div><details><summary style="cursor:pointer;padding:15px;color:white;background:#203b63;font-weight:700">View Instagram posts</summary><iframe title="Verso Alto Youth Sports on Instagram" loading="lazy" src="https://www.instagram.com/verso_alto_youth_sports/embed/" style="display:block;width:100%;max-width:500px;height:520px;margin:auto;border:0;background:white"></iframe></details></div>
<div style="background:#12264a;color:white;border-radius:18px;overflow:hidden;text-align:center;padding:22px 0 0"><div style="font-size:1.35rem"><a style="color:inherit;text-decoration:underline;text-underline-offset:4px;font-weight:700" href="https://www.facebook.com/profile.php?id=61597165126596" target="_blank" rel="noopener noreferrer">Facebook ↗</a></div><div style="color:#dbe6fa;margin:6px 0 16px;overflow-wrap:anywhere">Verso Alto Youth Sports</div><details><summary style="cursor:pointer;padding:15px;color:white;background:#203b63;font-weight:700">View Facebook posts</summary><iframe title="Verso Alto Youth Sports on Facebook" loading="lazy" src="https://www.facebook.com/plugins/page.php?href=https%3A%2F%2Fwww.facebook.com%2Fprofile.php%3Fid%3D61597165126596&amp;tabs=timeline&amp;width=500&amp;height=520&amp;adapt_container_width=true&amp;show_facepile=false" style="display:block;width:100%;max-width:500px;height:520px;margin:auto;border:0;background:white"></iframe></details></div>
</div></div></section>'''
home = home.replace('  <section class="quote">', home_extra + '  <section class="quote">', 1)
page('/', 'Verso Alto Youth Sports | Faith-Based Youth Soccer & Sports in Gilbert, Mesa & the East Valley AZ',
     'Verso Alto Youth Sports brings Catholic tradition and Christian values to youth soccer in Gilbert, AZ. Ages 3–8. East Valley families of all faiths welcome.',
     home, 'home', home=True)

# SPORTS
sp = sec('sports').replace('<div class="sports-grid" data-sportcards></div>', f'<div class="sports-grid">{sport_cards()}</div>')
sp = sp.replace('<span class="eyebrow">Sports</span>', '<nav class="crumbs"><a href="@/">Home</a><span class="sep">/</span><span>Sports</span></nav>\n      <span class="eyebrow">Sports</span>')
page('/sports/', 'Youth Sports Programs in the East Valley, AZ', 'Explore Verso Alto Youth Sports programs: co-ed youth soccer in Spring 2027 plus baseball, basketball and flag football coming soon for East Valley, Arizona families.', sp, 'sports')

for key, title, desc in [
 ('soccer', 'Youth Soccer for Ages 3–8 in Gilbert, AZ | Christian Values', 'Explore youth soccer rooted in Catholic tradition and Christian values at McQueen Park in Gilbert. Ages 3–8, including preschoolers. No tryouts. ESA accepted.'),
 ('baseball', 'Youth Baseball (Coming Soon) — East Valley, AZ', 'Youth baseball is coming to Verso Alto Youth Sports in Arizona\'s East Valley. Faith-centered, affordable, and fun. Join the interest list.'),
 ('basketball', 'Youth Basketball (Coming Soon) — East Valley, AZ', 'Youth basketball is coming to Verso Alto Youth Sports in Arizona\'s East Valley. Faith-centered, affordable, and fun. Join the interest list.'),
 ('football', 'Youth Flag Football (Coming Soon) — East Valley, AZ', 'Non-contact youth flag football is coming to Verso Alto Youth Sports in Arizona\'s East Valley. Faith-centered, affordable, and fun. Join the interest list.')]:
    b = sec(key)
    if key == 'soccer':
        b = b.replace('Kids build real soccer skills while they grow in faith and character.', 'Our Catholic tradition and Christian values shape how we play. Coaches teach kids to encourage teammates, respect opponents and welcome newcomers. Our 3–4 division introduces preschoolers to soccer with short, four-on-four games.')
    b = re.sub(r'<a href="@/sports/" class="back">← All sports</a><br/>', f'<nav class="crumbs"><a href="@/">Home</a><span class="sep">/</span><a href="@/sports/">Sports</a><span class="sep">/</span><span>{next(x['name'] for x in SPORTS if x['key'] == key)}</span></nav>', b)
    related = [a for a in ARTICLES if key in a['body'] or (key == 'soccer' and a['tag'] == 'Soccer')][:3]
    if key != 'soccer': related = [a for a in ARTICLES if a['slug'] in ('welcome-to-verso-alto-youth-sports', 'building-character-through-youth-sports', 'why-coach-youth-sports')]
    b += f'''
  <section class="sec" style="padding-top:0">
    <div class="wrap">
      <div class="sec-head reveal"><span class="eyebrow">Read more</span><h2 class="display">Helpful <span class="grad">articles</span></h2></div>
      <div class="posts">{''.join(post_card(a, i) for i, a in enumerate(related))}</div>
      <p class="note reveal">Serving families in <a href="@/service-area/#gilbert" style="color:var(--gold);font-weight:700">Gilbert</a>, <a href="@/service-area/#mesa" style="color:var(--gold);font-weight:700">Mesa</a>, <a href="@/service-area/#chandler" style="color:var(--gold);font-weight:700">Chandler</a>, <a href="@/service-area/#queen-creek" style="color:var(--gold);font-weight:700">Queen Creek</a> and the <a href="@/service-area/" style="color:var(--gold);font-weight:700">greater East Valley</a>.</p>
    </div>
  </section>'''
    page(ROUTES[key], title, desc, b, 'sports')

# ABOUT
ab = sec('about')
ab = ab.replace('<span class="eyebrow">About us</span>', '<nav class="crumbs"><a href="@/">Home</a><span class="sep">/</span><span>About</span></nav>\n      <span class="eyebrow">About us</span>')
ab = ab.replace('<p style="color:var(--muted);margin-top:1rem">We pursue excellence in sport, faith, character, and service. Children and families of all faiths are welcome.</p>',
 '<p style="color:var(--muted);margin-top:1rem">We pursue excellence in sport, faith, character, and service. Children and families of all faiths are welcome.</p>\n        <p style="color:var(--muted);margin-top:1rem">Based in Gilbert and serving families across Arizona\'s East Valley — including Mesa, Chandler, Queen Creek and Tempe — we\'re starting with <a href="@/sports/soccer/" style="color:var(--gold);font-weight:700">co-ed youth soccer</a> and growing into an all-sport league. Read <a href="@/blog/welcome-to-verso-alto-youth-sports/" style="color:var(--gold);font-weight:700">our story</a>.</p>')
page('/about/', 'About Us — Faith-Based Youth Sports in Arizona', 'Verso Alto Youth Sports, Inc. is an Arizona 501(c)(3) nonprofit providing affordable, Christ-centered youth sports for East Valley families. Inspired by St. Pier Giorgio Frassati.', ab, 'about')

# FAQ
fq = sec('faq')
fq = fq.replace('<span class="eyebrow">FAQ</span>', '<nav class="crumbs"><a href="@/">Home</a><span class="sep">/</span><span>FAQ</span></nav>\n      <span class="eyebrow">FAQ</span>')
extra_faq = '''
        <div class="faq reveal"><button><span>What areas do you serve?</span><i class="pm"></i></button><div class="ans"><div><p>Our first season will be played in the East Valley, and we welcome families from Gilbert, Mesa, Chandler, Queen Creek, Tempe, Scottsdale, Phoenix and every city and town in Maricopa County. See our service area page for details on each city.</p></div></div></div>
        <div class="faq reveal"><button><span>How can I support Verso Alto Youth Sports?</span><i class="pm"></i></button><div class="ans"><div><p>You can make a one-time gift, become a monthly supporter, or reach out about coaching and partnerships. Visit our Support page for all the ways to give.</p></div></div></div>
      </div>'''
fq = fq.replace('\n      </div>\n      <p class="noresults"', extra_faq + '\n      <p class="noresults"', 1)
fq += '''
  <section class="sec" style="padding-top:0"><div class="wrap" style="max-width:880px"><p class="note reveal">More answers: <a href="@/service-area/" style="color:var(--gold);font-weight:700">Service area</a> · <a href="@/support/" style="color:var(--gold);font-weight:700">Ways to support</a> · <a href="@/policies/" style="color:var(--gold);font-weight:700">Policies &amp; Forms</a> · <a href="@/blog/using-arizona-esa-funds-for-youth-sports/" style="color:var(--gold);font-weight:700">Using Arizona ESA funds</a></p></div></section>'''
FAQ_LD = None
qs = re.findall(r'<button><span>(.*?)</span>.*?<p>(.*?)</p>', fq, re.S)
FAQ_LD = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": html.unescape(q), "acceptedAnswer": {"@type": "Answer", "text": html.unescape(re.sub('<[^>]+>', '', a))}} for q, a in qs]}
page('/faq/', 'FAQ — Youth Sports Questions from East Valley Families', 'Answers about cost, Arizona ESA funds, season dates, locations and more for Verso Alto Youth Sports in Gilbert, Mesa, Chandler and the East Valley.', fq, 'faq', ld=FAQ_LD)

# CONTACT
ct = sec('contact')
ct = ct.replace('<span class="eyebrow">Contact</span>', '<nav class="crumbs"><a href="@/">Home</a><span class="sep">/</span><span>Contact</span></nav>\n      <span class="eyebrow">Contact</span>')
ct = ct.replace('<option>Giving</option>', '<option>Giving</option><option>Sponsorship</option>')
page('/contact/', 'Contact Us', 'Contact Verso Alto Youth Sports in Gilbert, AZ about Spring 2027 youth soccer, coaching, sponsorships or partnerships. Email or call (480) 493-0639.', ct, 'contact')

# POLICIES
pol_list = ''.join(f'''<a class="pol reveal" style="transition-delay:{i*.07:.2f}s" href="@{ROUTES[k]}"><span class="ic"><svg><use href="#doc"/></svg></span>
  <span><b>{esc(v['title'])}</b><span class="d">{esc(v['d'])}</span></span><span class="arr">→</span></a>''' for i, (k, v) in enumerate(POL.items()))
pl = sec('policies').replace('<div class="pol-list" id="polList"></div>', f'<div class="pol-list">{pol_list}</div>')
pl = pl.replace('<span class="eyebrow">Policies &amp; Forms</span>', '<nav class="crumbs"><a href="@/">Home</a><span class="sep">/</span><span>Policies &amp; Forms</span></nav>\n      <span class="eyebrow">Policies &amp; Forms</span>', 1)
page('/policies/', 'Policies & Forms', 'Privacy, refund, participation waiver, concussion and child protection policies for Verso Alto Youth Sports families in Arizona.', pl, 'faq')
for k, v in POL.items():
    body = conv_hash_links(rd(f'policy_{k}.html'))
    if k == 'privacy':
        body = body.replace('Last Updated: November 14, 2026', 'Last Updated: January 1, 2027', 1)
        body = body.replace('<h2>12. Parent and Guardian Rights</h2>', '''<h3>Optional website analytics</h3>
<p>On our public website, adults may choose to allow Google Analytics to use analytics cookies and measure visits, referral sources, page views and clicks on public links so we can understand and improve our outreach. Analytics does not run unless you allow it. It is not installed on the private My Verso Alto portal, registration forms or payment pages by this website, and we do not send child or family details, form contents, account records or payment information to this analytics property. Advertising personalization and advertising cookies are disabled.</p>
<p>You can decline or change your choice using Analytics preferences at the bottom of the public website. Learn how Google uses data at <a href="https://policies.google.com/technologies/partner-sites" style="text-decoration:underline">Google's explanation of data use on partner sites</a>.</p>
<h2>12. Parent and Guardian Rights</h2>''', 1)
    b = phero('Policies &amp; Forms', f'<span style="font-size:clamp(2.4rem,6.5vw,5.6rem)">{esc(v["title"])}</span>', None,
              crumbs=[('Home', '/'), ('Policies &amp; Forms', '/policies/'), (esc(v['title']), None)], orb='var(--sky)')
    b += f'''
  <section class="sec" style="padding-top:60px">
    <div class="wrap doc">
      <a href="@/policies/" class="back">← All policies &amp; forms</a>
      {body}
    </div>
  </section>'''
    page(ROUTES[k], v['title'], f"{v['title']} for Verso Alto Youth Sports, Inc., an Arizona faith-based youth sports nonprofit. {v['d']}", b, 'faq')

# SUPPORT
sup = phero('Support', '<span>Support our</span><br/><span class="grad" style="animation-delay:.12s">mission</span>',
  'Your generosity helps us provide affordable, faith-centered youth sports programs where children can grow in friendship, character, and sportsmanship — for families across Gilbert, Mesa, Chandler and Arizona\'s East Valley.',
  crumbs=[('Home', '/'), ('Support', None)])
def tier(name, amt, link, blurb, feature=False):
    return f'''<div class="tier reveal{' feature' if feature else ''}">
      <h3>{name}</h3><div class="amt">${amt}<small> / month</small></div><p>{blurb}</p>
      <a class="btn btn-gold give" href="{link}" target="_blank" rel="noopener">Give Monthly {ARROW}</a></div>'''
sup += f'''
  <section class="sec" style="padding-top:60px" id="give-once">
    <div class="wrap">
      <div class="give-once reveal zoom">
        <div class="sunburst"></div>
        <div style="position:relative"><span class="eyebrow" style="color:var(--ink)">One-time gift</span><h2 class="display">Make a one-time donation</h2><p>Every gift helps support our programs and the families we serve.</p></div>
        <div style="position:relative;display:flex;flex-direction:column;gap:.8rem;align-items:flex-start">
          <a class="btn btn-dark give" href="{STRIPE['once']}" target="_blank" rel="noopener">Give Once {ARROW}</a>
          <small style="font-weight:600">Secure checkout through Stripe</small>
        </div>
      </div>
    </div>
  </section>
  <section class="sec" style="padding-top:0" id="monthly">
    <div class="wrap">
      <div class="sec-head center reveal"><span class="eyebrow" style="justify-content:center">Monthly giving</span><h2 class="display">Become a monthly <span class="grad">supporter</span></h2><p>Recurring gifts give us steady support to keep registration affordable for every East Valley family.</p></div>
      <div class="tiers">
        {tier('Friends of Verso Alto', 10, STRIPE['friends'], 'A simple way to stand with our players and families every month.')}
        {tier('Family Supporter', 25, STRIPE['family'], 'Helps cover equipment, field rentals, and more for local kids.', feature=True)}
        {tier('Mission Partner', 50, STRIPE['partner'], 'Makes a lasting impact on faith-centered youth sports in Arizona.')}
      </div>
    </div>
  </section>
  <section class="sec" style="padding-top:0" id="sponsors">
    <div class="wrap">
      <div class="sponsor reveal">
        <div>
          <span class="eyebrow">Sponsors</span>
          <h2 class="display" style="font-size:clamp(2.4rem,5vw,4rem);margin:.8rem 0 1rem">Local business <span class="grad">sponsors</span></h2>
          <p class="lead">Partner with Verso Alto Youth Sports to support kids and families in Gilbert, Mesa, Chandler, Queen Creek and across the East Valley — and show your community what your business stands for.</p>
        </div>
        <div>
          <ul class="checks" style="margin-top:0">
            <li>Support affordable, faith-centered youth sports in Arizona</li>
            <li>Connect with local East Valley families</li>
            <li>Sponsorship packages are being finalized</li>
          </ul>
          <div class="btnrow">
            <span class="btn btn-pending" aria-disabled="true">⏳ Sponsorships coming soon</span>
            <a class="btn btn-ghost" href="@/contact/?topic=Sponsorship">Ask about sponsoring</a>
          </div>
        </div>
      </div>
    </div>
  </section>
  <section class="sec" style="padding-top:0" id="other-ways">
    <div class="wrap">
      <div class="sec-head reveal"><span class="eyebrow">Other ways to help</span><h2 class="display">Every hand lifts us <span class="grad">higher</span></h2></div>
      <div class="mini-ways">
        <div class="way reveal"><span class="em">🙏</span><h3>Pray</h3><p>Lift up our players, families, and coaches. Prayer is the foundation of everything we do.</p><a class="link" href="@/about/">Our mission →</a></div>
        <div class="way reveal" style="transition-delay:.08s"><span class="em">📣</span><h3>Coach</h3><p>Share your love of the game and help young athletes grow in skill and character.</p><a class="link" href="@/contact/?topic=Coaching">I want to coach →</a></div>
        <div class="way reveal" style="transition-delay:.16s"><span class="em">🤝</span><h3>Partner</h3><p>Churches, schools, and local organizations — let's build something great together.</p><a class="link" href="@/contact/?topic=Partnering">Become a partner →</a></div>
      </div>
      <p class="note reveal">Verso Alto Youth Sports, Inc. is an Arizona nonprofit corporation and a 501(c)(3) tax-exempt organization. Donations are tax-deductible to the extent allowed by law. Read our <a href="@/blog/why-coach-youth-sports/" style="color:var(--gold);font-weight:700">guide to coaching</a> or our <a href="@/blog/welcome-to-verso-alto-youth-sports/" style="color:var(--gold);font-weight:700">welcome post</a>.</p>
    </div>
  </section>'''
page('/support/', 'Support Our Mission — Donate to Arizona Youth Sports', 'Donate to Verso Alto Youth Sports, an Arizona 501(c)(3) faith-based youth sports nonprofit. Give once or monthly to keep East Valley youth sports affordable.', sup, 'support')

# SERVICE AREA (Maricopa County) + one page per city
def city_card(c, i=0):
    sl = slug(c['name'])
    return f"""<a class="city reveal{' home' if c.get('home') else ''}" style="transition-delay:{(i%3)*.06:.2f}s" href="@/service-area/{sl}/"><h3>{esc(c['name'])}, AZ</h3><p>{esc(c['tag'])}</p><span class="go">Youth sports in {esc(c['name'])} →</span></a>"""
jump = ''.join(f'<a class="chip" href="#{rid}">{esc(rname)}</a>' for rid, rname, _, _ in REGIONS)
regions_html = ''
for rid, rname, sub, cs in REGIONS:
    cards = ''.join(city_card(dict(c, region=rid), i) for i, c in enumerate(cs))
    regions_html += f"""<section class="region" id="{rid}"><div class="region-head reveal"><h2 class="display">{esc(rname)}</h2><small>{esc(sub)} · {len(cs)} {'city' if len(cs)==1 else 'cities & towns'}</small></div><div class="cities">{cards}</div></section>"""
sa = phero('Service area', '<span>Serving</span> <span class="grad" style="animation-delay:.1s">Maricopa County</span>',
  f'Verso Alto Youth Sports serves families in {len(CITIES)} cities and towns across Maricopa County, Arizona — starting with Saturday-morning youth soccer in the East Valley.',
  crumbs=[('Home', '/'), ('Service area', None)], orb='var(--grass)')
sa += f"""
  <section class="sec" style="padding-top:60px">
    <div class="wrap">
      <div class="split reveal" style="align-items:start">
        <div>
          <span class="eyebrow">Where we play</span>
          <h2 class="display h2">East Valley <span class="grad">home field</span></h2>
          <p class="lead">Spring 2027 <a href="@/sports/soccer/" style="color:var(--gold);font-weight:700">co-ed youth soccer</a> for ages 3–8 will be played at McQueen Park on Saturdays from 8:00 a.m. to 11:30 a.m., April 3–May 15, 2027. Families in <a href="@/service-area/gilbert/" style="color:var(--gold);font-weight:700">Gilbert</a>, <a href="@/service-area/mesa/" style="color:var(--gold);font-weight:700">Mesa</a>, <a href="@/service-area/chandler/" style="color:var(--gold);font-weight:700">Chandler</a>, <a href="@/service-area/queen-creek/" style="color:var(--gold);font-weight:700">Queen Creek</a> and <a href="@/service-area/tempe/" style="color:var(--gold);font-weight:700">Tempe</a> are just minutes away.</p>
        </div>
        <div class="panel">
          <p style="color:var(--muted)">Live elsewhere in Maricopa County? You're welcome to join us now, and as we grow into <a href="@/sports/" style="color:var(--gold);font-weight:700">baseball, basketball, and flag football</a> we hope to bring programs closer to every part of the Valley. <a class="interest" href="{FORM}" target="_blank" rel="noopener" style="color:var(--gold);font-weight:700">Join the interest list</a> and tell us where you are.</p>
        </div>
      </div>
      <div class="chips reveal" style="margin-top:2.4rem">{jump}</div>
      {regions_html}
    </div>
  </section>"""
SA_LD = {"@context": "https://schema.org", "@type": "ItemList", "name": "Verso Alto Youth Sports service area — Maricopa County, AZ",
         "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": f"{c['name']}, AZ"} for i, c in enumerate(CITIES)]}
page('/service-area/', 'Service Area — Youth Sports Across Maricopa County, AZ',
     f"Verso Alto Youth Sports serves {len(CITIES)} cities and towns across Maricopa County, AZ — Gilbert, Mesa, Chandler, Queen Creek, Tempe, Phoenix, Scottsdale, Glendale, Peoria and more.",
     sa, 'about', ld=SA_LD)

ART_POOL = ['welcome-to-verso-alto-youth-sports', 'using-arizona-esa-funds-for-youth-sports', 'spring-2027-soccer-season-preview', 'what-to-expect-first-season-ages-3-4', 'building-character-through-youth-sports', 'why-coach-youth-sports']
ABY = {a['slug']: a for a in ARTICLES}
for ci, c in enumerate(CITIES):
    name, sl = c['name'], slug(c['name'])
    near = ''.join(f'<a class="chip" href="@/service-area/{slug(n)}/">{esc(n)}, AZ</a>' for n in c['nearby'])
    picks = [ABY[ART_POOL[(ci + k) % len(ART_POOL)]] for k in (0, 2, 4)]
    where = ("just minutes from our planned East Valley fields" if c.get('home') else
             "a drive away from our East Valley fields — and we hope to bring programs closer as we grow")
    body = phero(f'Youth sports in {esc(name)}, AZ', f'<span>{esc(name)}</span>', esc(c['tag']),
                 crumbs=[('Home', '/'), ('Service area', '/service-area/'), (esc(name), None)], orb='var(--grass)' if c.get('home') else 'var(--gold)',
                 extra=f'<span class="soon-badge{" live" if c.get("home") else ""}">{"● East Valley home field" if c.get("home") else "Maricopa County · " + esc(c["region_name"])}</span>')
    body += f"""
  <section class="sec" style="padding-top:60px">
    <div class="wrap split" style="align-items:start">
      <div class="reveal left">
        <span class="eyebrow">About {esc(name)}</span>
        <h2 class="display h2">Families in <span class="grad">{esc(name)}</span></h2>
        <p class="lead">{esc(c['about'])}</p>
        <h3 class="city-sub">Verso Alto Youth Sports in {esc(name)}</h3>
        <p style="color:#d4dcf0">{esc(c['fit'])}</p>
        <div class="btnrow">{INTEREST_BTN()}<a class="btn btn-ghost" href="@/sports/soccer/">Youth soccer details</a></div>
      </div>
      <div class="panel reveal right">
        <span class="eyebrow">At a glance</span>
        <ul class="facts-list">
          <li><b>City</b><span>{esc(name)}, Arizona</span></li>
          <li><b>County</b><span>Maricopa County</span></li>
          <li><b>Area</b><span>{esc(c['region_name'])}</span></li>
          <li><b>Now forming</b><span><a href="@/sports/soccer/">Co-ed soccer, ages 3–8</a> · Spring 2027</span></li>
          <li><b>Coming soon</b><span><a href="@/sports/baseball/">Baseball</a>, <a href="@/sports/basketball/">basketball</a>, <a href="@/sports/flag-football/">flag football</a></span></li>
          <li><b>Tryouts</b><span>None — every child plays</span></li>
          <li><b>Payment</b><span>Affordable · <a href="@/blog/using-arizona-esa-funds-for-youth-sports/">Arizona ESA accepted</a></span></li>
        </ul>
      </div>
    </div>
  </section>
  <section class="sec" style="padding-top:0">
    <div class="wrap" style="max-width:900px">
      <div class="sec-head reveal"><span class="eyebrow">{esc(name)} family FAQ</span><h2 class="display" style="font-size:clamp(2rem,4.5vw,3.2rem)">Questions from <span class="grad">{esc(name)}</span> parents</h2></div>
      <div class="qa reveal">
        <h3>Where will {esc(name)} kids play?</h3>
        <p>Spring 2027 games are at McQueen Park on Saturdays from 8:00 a.m. to 11:30 a.m., April 3–May 15. For {esc(name)} families, that's {where}. <a href="@/sports/soccer/">See season and registration details</a>.</p>
        <h3>Can {esc(name)} families use Arizona ESA funds?</h3>
        <p>Yes. Verso Alto Youth Sports is an approved Arizona ESA vendor. Choose ESA at registration and you'll receive an invoice for ClassWallet. <a href="@/blog/using-arizona-esa-funds-for-youth-sports/">Here's how it works.</a></p>
        <h3>Do we need to belong to a particular church to join?</h3>
        <p>No. Our programs are Christ-centered, and families of all faiths and backgrounds in {esc(name)} and across Maricopa County are welcome. <a href="@/faq/">See the full FAQ.</a></p>
      </div>
      <div class="sec-head reveal" style="margin-top:3rem;margin-bottom:1.2rem"><span class="eyebrow">Nearby</span></div>
      <div class="chips reveal">{near}<a class="chip" href="@/service-area/">All Maricopa County cities →</a></div>
    </div>
  </section>
  <section class="sec" style="padding-top:0">
    <div class="wrap">
      <div class="sec-head reveal"><span class="eyebrow">For {esc(name)} sports families</span><h2 class="display" style="font-size:clamp(2rem,4.5vw,3.2rem)">Helpful <span class="grad">articles</span></h2></div>
      <div class="posts">{''.join(post_card(a, i) for i, a in enumerate(picks))}</div>
    </div>
  </section>"""
    ld = {"@context": "https://schema.org", "@type": "Service", "name": f"Youth sports in {name}, AZ",
          "serviceType": "Youth sports league", "provider": {"@type": "SportsOrganization", "name": "Verso Alto Youth Sports"},
          "areaServed": {"@type": "City", "name": f"{name}, AZ", "containedInPlace": {"@type": "AdministrativeArea", "name": "Maricopa County, Arizona"}},
          "description": c['fit']}
    page(f'/service-area/{sl}/', f'Youth Sports in {name}, AZ — Faith-Based Youth Soccer',
         f"Faith-centered, affordable youth soccer for {name}, AZ families with kids ages 3–8. No tryouts, Arizona ESA accepted. Baseball, basketball & flag football coming soon.",
         body, 'about', ld=ld)

# BLOG INDEX
tags = ['All'] + sorted({a['tag'] for a in ARTICLES})
chips = ''.join(f'<button class="chip{" on" if t == "All" else ""}" data-filter="{t}">{t}</button>' for t in tags)
bl = phero('Verso Alto Youth Sports', '<span>News &amp;</span> <span class="grad" style="animation-delay:.1s">Resources</span>',
  'Our story, league news and practical guides for East Valley families — Arizona ESA, Spring 2027 soccer, faith, sport and volunteering.',
  crumbs=[('Home', '/'), ('News &amp; Resources', None)], orb='var(--sun)')
bl += f'''
  <section class="sec" style="padding-top:60px">
    <div class="wrap">
      <div class="chips reveal" style="margin-bottom:2rem">{chips}</div>
      <div class="posts">{''.join(post_card(a, i) for i, a in enumerate(ARTICLES))}</div>
    </div>
  </section>'''
BLOG_LD = {"@context": "https://schema.org", "@type": "Blog", "name": "Verso Alto Youth Sports News & Resources", "url": SITE + "/blog/",
           "blogPost": [{"@type": "BlogPosting", "headline": a['title'], "datePublished": a['date'], "dateModified": a['modified'], "url": f"{SITE}/blog/{a['slug']}/"} for a in ARTICLES]}
page('/blog/', 'News & Resources — Arizona Youth Soccer & Families', 'Read our founder story, Arizona ESA guide, Spring 2027 youth soccer details, first-season tips, faith and character, and coaching resources for East Valley families.', bl, 'blog', ld=BLOG_LD)

# ARTICLES
for a in ARTICLES:
    words = len(re.sub('<[^>]+>', ' ', a['body']).split()); mins = max(2, round(words / 220))
    idx = ARTICLES.index(a)
    same = [x for x in ARTICLES if x is not a and x['tag'] == a['tag']]
    others = [x for x in ARTICLES if x is not a and x not in same]
    rel3 = (same + others)[:3]
    nb = ''
    newer = ARTICLES[idx - 1] if idx > 0 else None
    older = ARTICLES[idx + 1] if idx + 1 < len(ARTICLES) else None
    b = phero('News &amp; Resources', f'<span style="font-size:clamp(2.2rem,5.6vw,4.6rem);line-height:1">{esc(a["title"])}</span>', None,
              crumbs=[('Home', '/'), ('News &amp; Resources', '/blog/'), (esc(a['tag']), None)], orb='var(--sun)',
              extra=f'<div class="post-meta"><span class="tagpill t-{a["tag"]}">{a["tag"]}</span><time datetime="{a["modified"]}">Updated {fmt_date(a["modified"])}</time><span>· {mins} min read</span><span>· By {esc(a["author_label"])}</span></div>')
    b += f'''
  <section class="sec" style="padding-top:60px">
    <div class="wrap">
      <article class="prose">{a['body']}</article>
      <div class="local-links reveal">Serving youth sports families in <a href="@/service-area/#gilbert">Gilbert</a>, <a href="@/service-area/#mesa">Mesa</a>, <a href="@/service-area/#chandler">Chandler</a>, <a href="@/service-area/#queen-creek">Queen Creek</a>, <a href="@/service-area/#tempe">Tempe</a> and <a href="@/service-area/">across Maricopa County</a>. Explore <a href="@/sports/soccer/">youth soccer</a>, read our <a href="@/faq/">FAQ</a>, or <a href="@/support/">support our mission</a>.</div>
      <div class="post-cta reveal"><div><h3>Spring 2027 soccer</h3><p style="font-weight:600" data-soccer-message>Be the first to know when registration opens.</p></div>{INTEREST_BTN('btn')}</div>
      <div style="max-width:760px;margin:2rem auto 0;display:flex;justify-content:space-between;gap:1rem;flex-wrap:wrap">
        {f'<a class="back" style="margin:0" href="@/blog/{older["slug"]}/">← {esc(older["title"][:48])}{"…" if len(older["title"])>48 else ""}</a>' if older else '<span></span>'}
        {f'<a class="back" style="margin:0" href="@/blog/{newer["slug"]}/">{esc(newer["title"][:48])}{"…" if len(newer["title"])>48 else ""} →</a>' if newer else ''}
      </div>
      <div class="related"><div class="sec-head reveal"><span class="eyebrow">Keep reading</span><h2 class="display" style="font-size:clamp(2rem,4.5vw,3.2rem)">Related <span class="grad">articles</span></h2></div>
      <div class="posts">{''.join(post_card(x, i) for i, x in enumerate(rel3))}</div></div>
    </div>
  </section>'''
    ld = {"@context": "https://schema.org", "@type": "BlogPosting", "headline": a['title'], "description": a['desc'],
          "datePublished": a['date'], "dateModified": a['modified'], "author": {"@type": "Person" if a['author'] == "Stephen Hostutler" else "Organization", "name": a['author']},
          "publisher": {"@type": "Organization", "name": "Verso Alto Youth Sports"}, "mainEntityOfPage": f"{SITE}/blog/{a['slug']}/",
          "keywords": f"{a['tag']}, youth sports, Arizona, East Valley, Gilbert, Mesa, Chandler, faith-based youth sports, Christian youth sports"}
    page(f"/blog/{a['slug']}/", a['title'], a['desc'], b, 'blog', ld=ld)

# ---------------------------------------------------------------- single-file mode
def route_of(path):
    r = path.strip('/')
    return r or 'home'

def resolve_single(h):
    h = city_links(h)
    def fix(m):
        attr, target = m.group(1), m.group(2)
        if target.startswith('/assets/'):
            return f'{attr}=".{target}"'
        mm = re.match(r'([^?#]*)(\?[^#]*)?(#.*)?', target)
        r = route_of(mm.group(1)); q = mm.group(2) or ''; frag = (mm.group(3) or '')[1:]
        return f'{attr}="#{r}{"/" + frag if frag else ""}{q}"'
    return re.sub(r'(href|src)="@(/[^"]*)"', fix, h)

ROUTER = r"""
{
const $=(s,r=document)=>r.querySelector(s), $$=(s,r=document)=>[...r.querySelectorAll(s)];
const ALIAS={soccer:'sports/soccer',baseball:'sports/baseball',basketball:'sports/basketball',football:'sports/flag-football','sports/football':'sports/flag-football',privacy:'policies/privacy',refund:'policies/refund',waiver:'policies/waiver',concussion:'policies/concussion','child-protection':'policies/child-protection'};
const pages=$$('.page'), routes=pages.map(p=>p.dataset.route), wipe=$('#wipe');
const reduce=matchMedia('(prefers-reduced-motion: reduce)').matches;
let current=null;
function parse(){
  let h=decodeURIComponent(location.hash.slice(1)), q='';
  const qi=h.indexOf('?'); if(qi>=0){q=h.slice(qi+1); h=h.slice(0,qi)}
  h=h.replace(/^\/+|\/+$/g,''); if(ALIAS[h]) h=ALIAS[h]; if(!h) h='home';
  let r=h, sub='';
  while(r && !routes.includes(r)){const i=r.lastIndexOf('/'); sub=r.slice(i+1)+(sub?'/'+sub:''); r=i>0?r.slice(0,i):''}
  if(!r){ if(document.getElementById(h)){r=current||'home'; sub=h} else {r='home'; sub=''} }
  return {r, sub, q};
}
function show(){
  const {r, sub, q}=parse(), pg=pages[routes.indexOf(r)];
  document.body.classList.remove('menu-open');
  pages.forEach(p=>p.classList.toggle('active', p===pg));
  const sec=pg.dataset.section;
  $$('#tabs [data-tab]').forEach(a=>a.classList.toggle('active', a.getAttribute('href').slice(1)===sec));
  $$('#mobileMenu .mm-item > a').forEach(a=>a.classList.toggle('active', a.getAttribute('href').slice(1)===sec));
  $$('#mobileMenu .mm-group').forEach(g=>g.classList.toggle('current', $('.mm-row > a',g).getAttribute('href').slice(1)===sec));
  $$('#mobileMenu .mm-sub a').forEach(a=>a.classList.toggle('active', a.getAttribute('href').slice(1)===r));
  document.title=pg.dataset.title;
  const md=$('meta[name=description]'); if(md) md.setAttribute('content', pg.dataset.desc);
  if(r==='contact' && q){const t=new URLSearchParams(q).get('topic'), s=$('#ft'); if(t&&s) [...s.options].forEach(o=>{if(o.text===t) s.value=o.text})}
  window.VA_setPill && window.VA_setPill();
  const el=sub && document.getElementById(sub);
  if(el){ setTimeout(()=>el.scrollIntoView({behavior: current===r?'smooth':'auto', block:'start'}), 30) } else if(current!==r){ window.scrollTo(0,0) }
  current=r; dispatchEvent(new Event('scroll'));
}
function go(){
  const {r}=parse();
  if(current===null || r===current || reduce || !wipe){ show(); return }
  wipe.className='in'; setTimeout(()=>{show(); wipe.className='out'; setTimeout(()=>wipe.className='',700)},520);
}
addEventListener('hashchange', go);
show();
}
"""

def build_single(out_dir):
    desktop, mobile = nav(None, None)
    pages_html = ''
    for p in PAGES:
        full_title = p['title'] if p['home'] else f"{p['title']} | Verso Alto Youth Sports"
        pages_html += f'<div class="page" data-route="{route_of(p["path"])}" data-section="{p["section"]}" data-title="{esc(full_title)}" data-desc="{esc(p["desc"])}">\n{p["body"]}\n</div>\n'
    home = PAGES[0]
    css = rd('site.css') + '\n' + PORTAL_STYLE; js = rd('site.js')
    doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>{esc(home['title'])}</title>
<meta name="description" content="{esc(home['desc'])}" />
<meta name="robots" content="index, follow, max-image-preview:large" />
<meta property="og:image" content="{PREVIEW_URL}{SOCIAL_IMAGE}" />
<meta name="twitter:card" content="summary_large_image" />
<meta name="twitter:image" content="{PREVIEW_URL}{SOCIAL_IMAGE}" />
<meta property="og:type" content="website" /><meta property="og:site_name" content="Verso Alto Youth Sports" />
<meta property="og:title" content="{esc(home['title'])}" /><meta property="og:description" content="{esc(home['desc'])}" />
<meta name="geo.region" content="US-AZ" /><meta name="geo.placename" content="Gilbert, Arizona" />
<meta name="theme-color" content="#0a1a36" />
<link rel="preconnect" href="https://fonts.googleapis.com" />
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
<link href="https://fonts.googleapis.com/css2?family=Anton&family=Inter:wght@300;400;500;600;700;800&family=Cormorant+Garamond:ital,wght@1,500;1,600&display=swap" rel="stylesheet" />
{rd('favicon.html').strip()}
<style>
{css}
</style>
{"".join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>' for x in [ORG_LD, WEBSITE_LD] + [p["ld"] for p in PAGES if p["ld"]])}
</head>
<body>
{rd('defs.html')}
<div id="progress"></div>
<canvas id="confetti" aria-hidden="true"></canvas>
<div id="wipe" aria-hidden="true"><i></i><i></i><i></i><i></i><i></i></div>
<div class="toast" id="toast" role="status"></div>
<header id="hdr">
  <div class="wrap nav">
    <a href="@/" class="brand header-brand" aria-label="Verso Alto Youth Sports home">{HEADER_WORDMARK}</a>
    {desktop}
    <a class="cta-mini interest" data-soccer-registration href="{FORM}" target="_blank" rel="noopener">Interest Form →</a>
    <a class="portal-cta" href="https://myversoalto.versoaltoyouthsports.com/" aria-label="My Verso Alto Parent Portal">Parent Portal <span aria-hidden="true">↗</span></a>
    <button class="burger" id="burger" aria-label="Menu" aria-expanded="false"><span></span><span></span><span></span></button>
  </div>
</header>
{mobile}
<main>
{pages_html}
</main>
{footer()}
<script>
{js}
</script>
<script>
{ROUTER}
</script>
</body>
</html>"""
    doc = resolve_single(doc)
    os.makedirs(out_dir, exist_ok=True)
    open(os.path.join(out_dir, 'index.html'), 'w', encoding='utf-8').write(doc)
    return doc

# ---------------------------------------------------------------- write
if os.path.exists(OUT):
    for n in os.listdir(OUT):
        if n in ('.git', '_build'): continue
        p = os.path.join(OUT, n)
        shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)
if SINGLE:
    build_single(OUT)
else:
  os.makedirs(os.path.join(OUT, 'assets'), exist_ok=True)
  with open(os.path.join(OUT, 'assets', 'site.css'), 'w', encoding='utf-8') as f: f.write(rd('site.css') + '\n' + PORTAL_STYLE)
  shutil.copy(os.path.join(SRC, 'site.js'), os.path.join(OUT, 'assets', 'site.js'))
  for p in PAGES:
      d = os.path.join(OUT, p['path'].strip('/'))
      os.makedirs(d, exist_ok=True)
      open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(render(p))
  today = datetime.date.today().isoformat()
  sm = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + ''.join(
      f'  <url><loc>{SITE}{p["path"]}</loc><lastmod>{next((a["modified"] for a in ARTICLES if p["path"] == "/blog/"+a["slug"]+"/"), today)}</lastmod></url>\n' for p in PAGES) + '</urlset>\n'
  open(os.path.join(OUT, 'sitemap.xml'), 'w').write(sm)
  # GitHub Pages has no server-side redirect configuration. Preserve old article URLs
  # with an immediate meta refresh, canonical target, and descriptive fallback link.
  assert all(dest in {p['path'] for p in PAGES} for dest in ARTICLE_REDIRECTS.values())
  for old_path, dest in ARTICLE_REDIRECTS.items():
      legacy_dir = os.path.join(OUT, old_path.strip('/'))
      os.makedirs(legacy_dir, exist_ok=True)
      target = esc(rel(old_path, dest))
      canonical = esc(SITE + dest)
      title = esc(next(p['title'] for p in PAGES if p['path'] == dest))
      with open(os.path.join(legacy_dir, 'index.html'), 'w', encoding='utf-8') as f:
          f.write(f'''<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="refresh" content="0; url={target}">
<link rel="canonical" href="{canonical}"><title>{title} | Verso Alto Youth Sports</title></head>
<body><p>This resource has moved. <a href="{target}">Continue to {title}</a>.</p></body></html>''')
  # Retired Google Sites address. Keep it out of the sitemap.
  legacy = os.path.join(OUT, 'home')
  os.makedirs(legacy, exist_ok=True)
  with open(os.path.join(legacy, 'index.html'), 'w', encoding='utf-8') as f:
      f.write(f'''<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta http-equiv="refresh" content="0; url={SITE}/">
<link rel="canonical" href="{SITE}/"><title>Verso Alto Youth Sports</title></head>
<body><a href="{SITE}/">Continue to Verso Alto Youth Sports</a></body></html>''')
branding = os.path.join(OUT, 'assets', 'branding')
os.makedirs(branding, exist_ok=True)
for filename in ('verso-alto-wordmark.png', 'verso-alto-header.png', 'verso-alto-stacked.webp', 'verso-alto-icon.png', 'verso-alto-social.png'):
    shutil.copyfile(os.path.join(SRC, filename), os.path.join(branding, filename))
open(os.path.join(OUT, 'robots.txt'), 'w').write('User-agent: *\nAllow: /\nDisallow: /_build/\n' + ('' if SINGLE else f'Sitemap: {SITE}/sitemap.xml\n'))
open(os.path.join(OUT, '.nojekyll'), 'w').write('')
if os.path.exists(os.path.join(SRC, 'og-image.png')): shutil.copy(os.path.join(SRC, 'og-image.png'), os.path.join(OUT, 'og-image.png'))
nf = '''<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8"/><meta name="viewport" content="width=device-width, initial-scale=1"/><title>Page not found | Verso Alto Youth Sports</title>
<style>body{margin:0;min-height:100vh;display:grid;place-items:center;text-align:center;font-family:Inter,system-ui,sans-serif;background:linear-gradient(180deg,#12264a,#0a1a36);color:#f3f5f8;padding:24px}h1{font-size:clamp(3rem,12vw,7rem);margin:0;color:#f2b632;font-family:Anton,Impact,sans-serif}a{display:inline-block;margin-top:24px;padding:14px 26px;border-radius:999px;background:linear-gradient(135deg,#f2b632,#ff8a3d);color:#0b1430;font-weight:800;text-decoration:none}</style></head>
<body><div><h1>404</h1><p>We couldn't find that page — but the heights are still waiting.</p><a id="home" href="/">Back to home</a></div>
<script>var b=location.pathname.indexOf('/verso-alto-youth-sports/')===0?'/verso-alto-youth-sports/':'/';document.getElementById('home').href=b;/*SINGLE*/</script></body></html>'''
if SINGLE:
    nf = nf.replace('/*SINGLE*/', "var r=location.pathname.slice(b.length).replace(/\\/+$/,'');if(r&&r.indexOf('.')<0)location.replace(b+'#'+r+location.hash.replace('#','/'));")
else:
    nf = nf.replace('/*SINGLE*/', '')
open(os.path.join(OUT, '404.html'), 'w').write(nf)
open(os.path.join(OUT, 'README.md'), 'w').write('''# Verso Alto Youth Sports — Website

Static multi-page site. Every page lives in its own folder (e.g. `sports/soccer/index.html`) so URLs read like `versoaltoyouthsports.com/sports/soccer/`.

Built from the `_build/` folder.\n\n- One-file mode (current, until the domain is connected): `python3 _build/build.py . --single` → everything in `index.html` with `#` links\n- Separate-pages mode (for the real domain): `python3 _build/build.py .` → clean URLs like `/sports/soccer/`\n\nRun it — edit sources there (pages, articles, cities, CSS, JS) and rebuild.
''')
print(f'built {len(PAGES)} pages -> {OUT}' + (' (single index.html)' if SINGLE else ''))

