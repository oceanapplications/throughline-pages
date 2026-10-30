#!/usr/bin/env python3
"""Generate the free app checker at /tools/china-app-checker/.

Run from the repo root:  python3 _partials/gen_checker.py && python3 _partials/apply_nav.py
OG card (needs Pillow, see README):  <venv>/bin/python _partials/gen_checker.py --og

Verdicts summarize the guides in guides/*.html. If a guide's answer changes, change its row here too.
Adult-site guides are deliberately left out.
"""
import html, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

UPDATED = 'October 2026'
URL = 'https://travelersvpn.com/tools/china-app-checker/'
OG_PATH = 'assets/og/china-app-checker.png'

STATUS = {
    'blocked': ('Blocked', 'red'),
    'geo': ('Not offered', 'amber'),
    'flaky': ('Unreliable', 'amber'),
    'catch': ('Works, with a catch', 'amber'),
    'works': ('Works', 'green'),
}

# id, name, search aliases, guide slug, status, one-line note,
# fix: 'tunnel' (a VPN or roaming eSIM restores it) or None,
# prep: pre-trip job keys from PREP below
def app(id, name, aliases, slug, status, note, fix='tunnel', prep=()):
    return dict(id=id, name=name, aliases=aliases, slug=slug, status=status, note=note, fix=fix, prep=list(prep))

CATEGORIES = [
    ('Messaging and calls', [
        app('whatsapp', 'WhatsApp', 'whats app', 'does-whatsapp-work-in-china', 'blocked', 'Blocked since 2017. Messages and calls fail on every mainland network, hotel wifi included.'),
        app('wechat', 'WeChat', 'weixin', 'can-tourists-use-wechat', 'works', 'Works without a VPN. Sign up at home with your own phone number.', None, ['wechat']),
        app('imessage', 'iMessage and FaceTime', 'facetime apple messages', 'does-imessage-work-in-china', 'works', 'Both work normally on wifi and cellular, because Apple operates inside China.', None),
        app('telegram', 'Telegram', '', 'does-telegram-work-in-china', 'blocked', 'Blocked since 2015 on all mainland networks.'),
        app('signal', 'Signal', '', 'does-signal-work-in-china', 'blocked', 'Blocked since March 2021 on all mainland networks.'),
        app('messenger', 'Messenger', 'facebook messenger', 'does-facebook-work-in-china', 'blocked', 'Blocked along with Facebook since 2009.'),
        app('line', 'Line', '', 'does-line-work-in-china', 'blocked', 'Blocked since 2015 on all networks.'),
        app('kakaotalk', 'KakaoTalk', 'kakao', 'does-line-work-in-china', 'blocked', 'Blocked on all networks, hotel wifi included.'),
        app('viber', 'Viber', '', 'does-viber-work-in-china', 'blocked', 'Messages hang and calls never connect.'),
        app('discord', 'Discord', '', 'does-discord-work-in-china', 'blocked', 'Blocked since July 2018 on all mainland networks.'),
    ]),
    ('Social', [
        app('instagram', 'Instagram', 'ig insta', 'can-you-use-instagram-in-china', 'blocked', 'Blocked since 2014. The app opens but the feed never refreshes.'),
        app('facebook', 'Facebook', 'fb meta', 'does-facebook-work-in-china', 'blocked', 'Blocked since July 2009 on all mainland networks.'),
        app('x', 'X (Twitter)', 'twitter', 'does-twitter-work-in-china', 'blocked', 'Blocked since June 2009 on all mainland networks.'),
        app('tiktok', 'TikTok', 'tik tok', 'does-tiktok-work-in-china', 'blocked', 'Blocked and never operated there. Douyin is the separate local app.'),
        app('threads', 'Threads', '', 'does-threads-work-in-china', 'blocked', 'Blocked since its 2023 launch, like every Meta app.'),
        app('snapchat', 'Snapchat', 'snap', 'does-snapchat-work-in-china', 'blocked', 'Blocked on all networks, hotel wifi included.'),
        app('reddit', 'Reddit', '', 'does-reddit-work-in-china', 'blocked', 'Blocked since August 2018 on all mainland networks.'),
        app('pinterest', 'Pinterest', '', 'does-pinterest-work-in-china', 'blocked', 'Blocked since March 2017 on all mainland networks.'),
        app('linkedin', 'LinkedIn', '', 'does-linkedin-work-in-china', 'blocked', 'The global site is unreachable, and the local versions closed in 2021 and 2023.'),
        app('tinder', 'Tinder, Bumble and Hinge', 'dating bumble hinge', 'does-tinder-work-in-china', 'blocked', 'All blocked. Facebook and Google logins break separately.'),
    ]),
    ('Google', [
        app('google', 'Google Search', 'search translate google translate', 'does-google-work-in-china', 'blocked', 'Blocked since 2014, along with Google Translate.'),
        app('gmail', 'Gmail', 'google mail', 'does-gmail-work-in-china', 'blocked', 'Blocked since 2014. Losing 2FA codes and bookings is the real trap.', 'tunnel', ['twofa']),
        app('googlemaps', 'Google Maps', 'maps', 'does-google-maps-work-in-china', 'blocked', 'Blocked, and offset by 50 to 500 meters even on a VPN. Use Apple Maps instead.', None, ['maps']),
        app('googledrive', 'Google Drive and Docs', 'docs sheets slides photos google photos', 'does-google-drive-work-in-china', 'blocked', 'Drive, Docs, Sheets, Slides and Photos are all blocked since 2014.', 'tunnel', ['offline']),
        app('youtube', 'YouTube', 'youtube music yt', 'does-youtube-work-in-china', 'blocked', 'Blocked since 2009, with YouTube Music. Premium downloads still play offline.', 'tunnel', ['download']),
        app('googleplay', 'Google Play', 'play store android', 'does-google-play-work-in-china', 'blocked', 'Apps will not install or update, so install everything before you fly.'),
    ]),
    ('Work and AI', [
        app('chatgpt', 'ChatGPT', 'openai gpt', 'does-chatgpt-work-in-china', 'blocked', 'Firewall-blocked, and OpenAI does not serve mainland China either.'),
        app('claude', 'Claude, Gemini and Perplexity', 'anthropic ai', 'does-chatgpt-work-in-china', 'blocked', 'Blocked the same way as ChatGPT.'),
        app('zoom', 'Zoom', '', 'does-zoom-work-in-china', 'catch', 'Mostly works without a VPN. Sign-in can be flaky and quality varies.', None),
        app('teams', 'Microsoft Teams', 'ms teams', 'does-microsoft-teams-work-in-china', 'catch', 'Mostly works, with variable quality. Some company tenants geo-fence sign-ins.', None),
        app('outlook', 'Outlook and Microsoft 365 email', 'hotmail office', 'does-outlook-work-in-china', 'works', 'Works without a VPN, with occasional slowdowns.', None),
        app('slack', 'Slack', '', 'does-slack-work-in-china', 'flaky', 'Not formally blocked, but messages hang and uploads stall on most networks.'),
        app('notion', 'Notion', '', 'does-notion-work-in-china', 'flaky', 'Loads slowly and drops syncs. Plan as if it is blocked.', 'tunnel', ['offline']),
        app('github', 'GitHub', 'git', 'does-github-work-in-china', 'flaky', 'Not blocked, but heavily throttled. Clones stall and raw downloads often fail.'),
        app('dropbox', 'Dropbox', '', 'does-dropbox-work-in-china', 'blocked', 'Blocked since 2014. Files will not sync and shared links fail.', 'tunnel', ['offline']),
        app('icloud', 'iCloud', 'apple id find my', 'does-icloud-work-in-china', 'works', 'Works without a VPN for foreign Apple IDs. Sync can be slow.', None),
    ]),
    ('Streaming and games', [
        app('netflix', 'Netflix', '', 'does-netflix-work-in-china', 'geo', 'Never launched in China. Downloads still play, and a VPN shows that server\'s catalog if Netflix does not flag it.', 'tunnel', ['download']),
        app('disney', 'Disney+', 'disney plus', 'does-disney-plus-work-in-china', 'geo', 'Never launched in China. Downloads made before arrival play offline.', 'tunnel', ['download']),
        app('hulu', 'Hulu, Peacock and Max', 'peacock hbo max', 'does-hulu-work-in-china', 'geo', 'Fail through their own geo-restrictions. Downloads made before arrival still play.', 'tunnel', ['download']),
        app('primevideo', 'Prime Video', 'amazon prime', 'does-amazon-work-in-china', 'geo', 'Geo-blocked by Amazon. Downloads made before arrival play fine.', 'tunnel', ['download']),
        app('spotify', 'Spotify', '', 'does-spotify-work-in-china', 'flaky', 'Streams stall or fail on most networks. Downloaded music plays, and Apple Music works.', 'tunnel', ['download']),
        app('twitch', 'Twitch', '', 'does-twitch-work-in-china', 'blocked', 'Blocked since September 2018 on all mainland networks.'),
        app('steam', 'Steam', 'games', 'does-steam-work-in-china', 'catch', 'Installed games usually run. The store is intermittent and community features are blocked.'),
        app('roblox', 'Roblox', '', 'does-roblox-work-in-china', 'blocked', 'Unreachable, and the licensed Chinese version shut down in 2021.'),
    ]),
    ('Money', [
        app('banking', 'US banking apps', 'bank chase bank of america citi amex', 'do-us-banking-apps-work-in-china', 'catch', 'Not blocked. The traps are SMS codes that never arrive and fraud flags on Chinese IPs.', None, ['twofa']),
        app('alipay', 'Alipay', '', 'how-to-set-up-alipay-as-a-tourist', 'works', 'Pays by QR code everywhere. Link your home card before you fly.', None, ['alipay']),
        app('applepay', 'Apple Pay', 'wallet', 'does-apple-pay-work-in-china', 'catch', 'Foreign cards are declined at most terminals. Use Alipay or WeChat Pay instead.', None, ['alipay']),
        app('paypal', 'PayPal', '', 'does-paypal-work-in-china', 'catch', 'The app generally loads, but Chinese merchants do not accept it.', None, ['twofa', 'alipay']),
        app('venmo', 'Venmo', '', 'does-paypal-work-in-china', 'geo', 'US-only by design, so it does not work anywhere abroad.', None, ['alipay']),
        app('coinbase', 'Coinbase, Binance and Kraken', 'crypto', 'does-coinbase-work-in-china', 'blocked', 'Blocked, and these exchanges do not serve mainland China either. Expect them to be unreachable.', None, ['twofa']),
    ]),
    ('Travel and reading', [
        app('uber', 'Uber', 'taxi lyft', 'does-uber-work-in-china', 'geo', 'No drivers on the mainland, and a VPN will not fix that. Use Didi.', None, ['didi']),
        app('airbnb', 'Airbnb and Booking.com', 'booking hotels', 'does-airbnb-work-in-china', 'catch', 'The apps load, but Airbnb has no mainland listings. Trip.com is the practical choice.', None, ['tripcom']),
        app('amazon', 'Amazon shopping', '', 'does-amazon-work-in-china', 'catch', 'The site and your orders load, but Amazon no longer delivers within China.', None),
        app('wikipedia', 'Wikipedia', 'wiki', 'does-wikipedia-work-in-china', 'blocked', 'Every language edition has been blocked since April 2019.'),
        app('news', 'Western news sites', 'nyt new york times bbc guardian reuters bloomberg wsj apple news', 'can-you-read-the-news-in-china', 'blocked', 'NYT, BBC, Reuters, Bloomberg, WSJ and The Guardian are all blocked. Email newsletters still arrive.'),
    ]),
]

# Pre-trip jobs, in the order they appear in a plan
PREP = {
    'download': ('Download your video and music at home', 'Offline downloads keep playing with no connection at all.', None),
    'twofa': ('Sort out your login codes', 'SMS codes and blocked inboxes are how travelers get locked out of accounts. Set up an authenticator app or backup codes.', 'china-pre-flight-checklist'),
    'offline': ('Save your work files for offline use', 'Anything that has not synced to your device may be unavailable when you land.', 'china-pre-flight-checklist'),
    'maps': ('Switch to Apple Maps', 'It works correctly in China without a VPN. Google Maps stays misaligned even on one.', 'does-google-maps-work-in-china'),
    'alipay': ('Set up Alipay', 'Takes about 15 minutes. Link your home card before you fly, since QR codes are how China pays.', 'how-to-set-up-alipay-as-a-tourist'),
    'wechat': ('Create your WeChat account', 'New accounts sometimes need extra verification, which is much easier to finish at home.', 'can-tourists-use-wechat'),
    'didi': ('Install Didi', 'It has an English interface and accepts foreign Visa and Mastercard.', 'does-uber-work-in-china'),
    'tripcom': ('Book through Trip.com', 'It flags the hotels that are licensed to host foreigners.', 'does-airbnb-work-in-china'),
}

POPULAR = ['whatsapp', 'instagram', 'gmail', 'googlemaps', 'youtube', 'wechat', 'chatgpt', 'netflix', 'banking', 'uber']

APPS = [a for _, group in CATEGORIES for a in group]
assert len({a['id'] for a in APPS}) == len(APPS)
for a in APPS:
    assert os.path.exists(f"guides/{a['slug']}.html"), a['slug']
    assert a['status'] in STATUS, a['id']
    assert all(p in PREP for p in a['prep']), a['id']
for k, (_, _, slug) in PREP.items():
    assert slug is None or os.path.exists(f'guides/{slug}.html'), k
assert all(any(a['id'] == p for a in APPS) for p in POPULAR)
COUNT = len(APPS)
NUM = {s: sum(a['status'] == s for a in APPS) for s in STATUS}

TITLE = 'Will my apps work in China? Free app checker (2026)'
DESC = f"Pick the apps you rely on and see which ones work in mainland China, which are blocked, and what to set up before you fly. {COUNT} apps, free, no signup."
OG_TITLE = 'Will my apps work in China? Check yours before you fly.'
OG_DESC = f"A free checker covering {COUNT} apps: what is blocked in mainland China, what still works, and your pre-trip to-do list."

CSS = '''
    .checker { background: var(--surface); border: 1px solid var(--border); border-radius: 16px; padding: 22px; margin: 0 0 30px; }
    .checker label { display: block; font-weight: 700; color: var(--text); margin-bottom: 10px; }
    .checker input {
      width: 100%; padding: 14px 16px; border-radius: 12px; border: 1px solid var(--border);
      background: var(--bg); color: var(--text); font-size: 16px; font-family: inherit;
    }
    .checker input:focus { outline: 2px solid var(--cyan); outline-offset: 1px; }
    .chips { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 12px; }
    .chip {
      padding: 7px 13px; border-radius: 999px; border: 1px solid var(--border); background: transparent;
      color: var(--text-dim); font-size: 14px; font-family: inherit; cursor: pointer;
    }
    .chip:hover { color: var(--text); border-color: var(--cyan); }
    .chip[aria-pressed="true"] { background: rgba(125, 224, 242, 0.14); border-color: var(--cyan); color: var(--text); }
    .chip[aria-pressed="true"]::after { content: " ×"; }
    #matches:empty, #picked:empty { display: none; }
    #nomatch { color: var(--text-dim); font-size: 15px; margin: 12px 0 0; }
    .hint { color: var(--text-dim); font-size: 14px; margin: 14px 0 0; }
    #results { margin: 0 0 34px; }
    .summary { font-size: 19px; font-weight: 700; color: var(--text); margin: 0 0 14px; }
    .result {
      background: var(--surface); border: 1px solid var(--border); border-left: 3px solid var(--tone);
      border-radius: 12px; padding: 14px 18px; margin-bottom: 10px;
    }
    .result h3 { margin: 0 0 4px; font-size: 16.5px; display: flex; flex-wrap: wrap; align-items: center; gap: 4px 10px; }
    .result p { margin: 0; font-size: 15px; color: var(--text-dim); }
    .plan { margin: 22px 0 0; padding: 0; list-style: none; counter-reset: step; }
    .plan li { counter-increment: step; position: relative; padding-left: 36px; margin: 12px 0; font-size: 15.5px; }
    .plan li::before {
      content: counter(step); position: absolute; left: 0; top: 1px; width: 24px; height: 24px; border-radius: 50%;
      background: rgba(125, 224, 242, 0.14); color: var(--cyan); font-size: 13px; font-weight: 700; text-align: center; line-height: 24px;
    }
    .share { margin-top: 18px; padding: 9px 15px; border-radius: 10px; border: 1px solid var(--border); background: transparent; color: var(--cyan); font: inherit; font-size: 14.5px; cursor: pointer; }
    .share:hover { border-color: var(--cyan); }
    .tag { display: inline-block; padding: 2px 9px; border-radius: 999px; font-size: 12.5px; font-weight: 700; white-space: nowrap; }
    .tone-red { --tone: var(--red); } .tone-amber { --tone: #F5C26B; } .tone-green { --tone: var(--green); }
    .tag.tone-red { color: var(--red); background: rgba(255, 107, 107, 0.13); }
    .tag.tone-amber { color: #F5C26B; background: rgba(245, 194, 107, 0.13); }
    .tag.tone-green { color: var(--green); background: rgba(74, 222, 128, 0.13); }
    .table-wrap { overflow-x: auto; margin: 10px 0 26px; }
    table.apps { width: 100%; border-collapse: collapse; font-size: 15px; }
    table.apps th, table.apps td { text-align: left; padding: 10px 12px 10px 0; border-bottom: 1px solid var(--border); vertical-align: top; color: var(--text-dim); }
    table.apps th { color: var(--text); font-size: 13px; }
    table.apps td:first-child { min-width: 130px; } table.apps td:nth-child(2) { white-space: nowrap; }
    article h3.group { font-size: 18px; margin: 26px 0 4px; color: var(--text); }
    @media (max-width: 640px) {
      table.apps thead { display: none; }
      table.apps tr { display: block; padding: 12px 0; border-bottom: 1px solid var(--border); }
      table.apps td { border: 0; padding: 0; }
      table.apps td:first-child { min-width: 0; display: inline-block; margin-right: 8px; }
      table.apps td:nth-child(2) { display: inline-block; }
      table.apps td:nth-child(3) { display: block; margin-top: 4px; }
    }
    pre.snippet { background: var(--bg); border: 1px solid var(--border); border-radius: 10px; padding: 12px 14px; overflow-x: auto; font-size: 13.5px; color: var(--text-dim); white-space: pre-wrap; word-break: break-word; }
'''

JS = r'''
  <script>
  (function () {
    var DATA = JSON.parse(document.getElementById('checker-data').textContent);
    var byId = {};
    DATA.apps.forEach(function (a) { byId[a.id] = a; });
    var input = document.getElementById('app-search');
    var matches = document.getElementById('matches');
    var nomatch = document.getElementById('nomatch');
    var pickedBox = document.getElementById('picked');
    var results = document.getElementById('results');
    var picked = [];
    var ORDER = { blocked: 0, geo: 1, flaky: 2, catch: 3, works: 4 };

    function el(tag, cls, text) {
      var n = document.createElement(tag);
      if (cls) n.className = cls;
      if (text != null) n.textContent = text;
      return n;
    }
    function guideLink(slug, text) {
      var a = el('a', null, text);
      a.href = '/guides/' + slug + '.html';
      return a;
    }
    function track(name, params) {
      if (typeof gtag === 'function') gtag('event', name, params || {});
    }
    function chip(a, pressed) {
      var b = el('button', 'chip', a.name);
      b.type = 'button';
      b.setAttribute('aria-pressed', pressed ? 'true' : 'false');
      b.addEventListener('click', function () { toggle(a.id); });
      return b;
    }
    function toggle(id) {
      var i = picked.indexOf(id);
      if (i >= 0) picked.splice(i, 1);
      else { picked.push(id); track('checker_add_app', { app: id }); }
      input.value = '';
      render();
    }
    function search(q) {
      q = q.trim().toLowerCase();
      if (!q) return DATA.popular.map(function (id) { return byId[id]; });
      return DATA.apps.filter(function (a) {
        return (a.name + ' ' + a.aliases).toLowerCase().indexOf(q) >= 0;
      }).slice(0, 12);
    }
    function renderMatches() {
      matches.textContent = '';
      var found = search(input.value);
      found.forEach(function (a) {
        if (picked.indexOf(a.id) < 0) matches.appendChild(chip(a, false));
      });
      nomatch.hidden = found.length > 0;
    }
    function planSteps(apps) {
      var steps = [];
      var tunnel = apps.filter(function (a) { return a.fix === 'tunnel'; });
      if (tunnel.length) {
        var li = el('li');
        li.appendChild(el('strong', null, 'Install a VPN or roaming eSIM before you fly.'));
        var names = tunnel.map(function (a) { return a.name; });
        var list = names.length > 1 ? names.slice(0, -1).join(', ') + ' and ' + names[names.length - 1] : names[0];
        li.appendChild(document.createTextNode(' That is what brings back ' + list + '. VPN sites and app stores are unreachable once you land, and an eSIM only covers cellular, not wifi. '));
        li.appendChild(guideLink('esim-or-vpn-for-china', 'Which one do you need?'));
        steps.push(li);
      }
      DATA.prepOrder.forEach(function (key) {
        var needed = apps.some(function (a) { return a.prep.indexOf(key) >= 0; });
        if (!needed) return;
        var p = DATA.prep[key];
        var item = el('li');
        item.appendChild(el('strong', null, p[0] + '.'));
        item.appendChild(document.createTextNode(' ' + p[1] + ' '));
        if (p[2]) item.appendChild(guideLink(p[2], 'Read the guide'));
        steps.push(item);
      });
      return steps;
    }
    function render() {
      pickedBox.textContent = '';
      picked.forEach(function (id) { pickedBox.appendChild(chip(byId[id], true)); });
      renderMatches();
      results.textContent = '';
      var qs = picked.length ? '?apps=' + picked.join(',') : location.pathname;
      history.replaceState(null, '', qs);
      if (!picked.length) return;
      var apps = picked.map(function (id) { return byId[id]; }).sort(function (a, b) { return ORDER[a.status] - ORDER[b.status]; });
      var broken = apps.filter(function (a) { return a.status === 'blocked' || a.status === 'geo' || a.status === 'flaky'; }).length;
      var catches = apps.some(function (a) { return a.status === 'catch'; });
      var one = apps.length === 1;
      var sum = broken > 0 ? (one ? 'This app' : broken + ' of your ' + apps.length + ' apps') + ' will not work reliably in mainland China.'
        : catches ? (one ? 'This app is not blocked, but it has a catch.' : 'None of these apps is blocked, but check the catches below.')
        : (one ? 'This app works' : 'All ' + apps.length + ' of these apps work') + ' in mainland China.';
      results.appendChild(el('p', 'summary', sum));
      apps.forEach(function (a) {
        var s = DATA.status[a.status];
        var card = el('div', 'result tone-' + s[1]);
        var h = el('h3');
        h.appendChild(guideLink(a.slug, a.name));
        h.appendChild(el('span', 'tag tone-' + s[1], s[0]));
        card.appendChild(h);
        card.appendChild(el('p', null, a.note));
        results.appendChild(card);
      });
      var steps = planSteps(apps);
      if (steps.length) {
        var head = el('h2', null, 'Your to-do list before you fly');
        var ol = el('ol', 'plan');
        steps.forEach(function (x) { ol.appendChild(x); });
        results.appendChild(head);
        results.appendChild(ol);
      }
      var share = el('button', 'share', 'Copy a link to this list');
      share.type = 'button';
      share.addEventListener('click', function () {
        track('checker_share', { count: picked.length });
        var done = function () { share.textContent = 'Link copied'; };
        if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(location.href).then(done, function () { share.textContent = location.href; });
        else share.textContent = location.href;
      });
      results.appendChild(share);
    }

    input.addEventListener('input', renderMatches);
    input.addEventListener('keydown', function (e) {
      if (e.key !== 'Enter') return;
      e.preventDefault();
      var first = search(input.value).filter(function (a) { return picked.indexOf(a.id) < 0; })[0];
      if (first && input.value.trim()) toggle(first.id);
    });
    var param = new URLSearchParams(location.search).get('apps');
    if (param) param.split(',').forEach(function (id) { if (byId.hasOwnProperty(id) && picked.indexOf(id) < 0) picked.push(id); });
    if (picked.length) track('checker_shared_open', { count: picked.length });
    render();
  })();
  </script>
'''


def esc(s):
    return html.escape(s, quote=True)


def table():
    out = []
    for cat, group in CATEGORIES:
        out.append(f'    <h3 class="group">{esc(cat)}</h3>\n    <div class="table-wrap"><table class="apps">\n      <thead><tr><th>App</th><th>Status</th><th>What to expect</th></tr></thead>\n      <tbody>')
        for a in group:
            label, tone = STATUS[a['status']]
            out.append(f'''        <tr><td><a href="/guides/{a['slug']}.html">{esc(a['name'])}</a></td><td><span class="tag tone-{tone}">{label}</span></td><td>{esc(a['note'])}</td></tr>''')
        out.append('      </tbody>\n    </table></div>')
    return '\n'.join(out)


FAQS = [
    ('How accurate is this checker?',
     f"Each verdict summarizes one of our guides and was last reviewed in {UPDATED}. These are not live network tests, and China's blocking changes, so test anything critical before you rely on it."),
    ('Does this apply to Hong Kong and Macau?',
     'No. It covers mainland China only. Hong Kong and Macau sit outside the Great Firewall, so most blocked apps work normally there.'),
    ('Do I need a VPN if none of my apps are blocked?',
     'Probably not. If everything you use shows as working, you can skip it and set up the local apps instead. Check the list again if you add apps later.'),
    ('Is using a VPN legal in China?',
     "It's a genuine grey area. China requires VPN services to be state-approved, and consumer travel VPNs are not. Documented enforcement has overwhelmingly targeted sellers, with occasional small fines for individual users."),
]


def faq_html():
    out = []
    for q, a in FAQS:
        out.append(f'    <details>\n      <summary>{esc(q)}</summary>\n      <p>{esc(a)}</p>\n    </details>')
    return '\n'.join(out)


def jsonld():
    tool = {
        '@context': 'https://schema.org', '@type': 'WebApplication',
        'name': 'China app checker', 'url': URL, 'description': DESC,
        'applicationCategory': 'TravelApplication', 'operatingSystem': 'Any',
        'isAccessibleForFree': True,
        'offers': {'@type': 'Offer', 'price': '0', 'priceCurrency': 'USD'},
        'publisher': {'@type': 'Organization', 'name': 'Supra Applications Inc.'},
    }
    faq = {
        '@context': 'https://schema.org', '@type': 'FAQPage',
        'mainEntity': [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in FAQS],
    }
    return '\n'.join(f'  <script type="application/ld+json">\n{json.dumps(x, indent=2)}\n  </script>' for x in (tool, faq))


def build():
    src = open('guides/china-pre-flight-checklist.html').read()
    pre = src.split('  <article>')[0]
    pre = re.sub(r'\n  <link rel="alternate" hreflang="[^"]*" href="[^"]*">', '', pre)
    sub = lambda pat, val: re.sub(pat, lambda m: m.group(1) + val + m.group(2), pre, count=1)
    pre = re.sub(r'<title>.*?</title>', lambda m: f'<title>{esc(TITLE)}</title>', pre, count=1)
    pre = sub(r'(<meta name="description" content=").*?(">)', esc(DESC))
    pre = sub(r'(<meta property="og:title" content=").*?(">)', esc(OG_TITLE))
    pre = sub(r'(<meta property="og:description" content=").*?(">)', esc(OG_DESC))
    pre = sub(r'(<meta property="og:url" content=").*?(">)', URL)
    pre = sub(r'(<meta property="og:image" content=").*?(">)', 'https://travelersvpn.com/' + OG_PATH)
    pre = sub(r'(<link rel="canonical" href=").*?(">)', URL)
    pre = pre.replace('</style>', CSS + '  </style>', 1)
    pre = pre.replace('<meta property="og:type" content="article">', '<meta property="og:type" content="website">', 1)

    fstart, fend = src.index('  <footer>'), src.index('</footer>') + len('</footer>')
    footer = src[fstart:fend]
    tracker = src[src.rindex('  <script>\n  document.addEventListener'):src.index('</body>')]

    data = {
        'apps': [{k: a[k] for k in ('id', 'name', 'aliases', 'slug', 'status', 'note', 'fix', 'prep')} for a in APPS],
        'status': STATUS, 'prep': PREP, 'prepOrder': list(PREP), 'popular': POPULAR,
    }
    data_json = json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')

    body = f'''  <article>
    <span class="eyebrow">Free tool · Updated {UPDATED}</span>
    <h1>Will my apps work in China?</h1>
    <p class="byline">Mainland China only · {COUNT} apps · No signup · Published by Traveler's VPN, a VPN for travelers</p>

    <div class="checker">
      <label for="app-search">Add the apps you use</label>
      <input id="app-search" type="search" placeholder="Try WhatsApp, Gmail or Netflix" autocomplete="off">
      <div class="chips" id="picked" aria-label="Your apps"></div>
      <div class="chips" id="matches" aria-label="Suggested apps"></div>
      <p id="nomatch" hidden>That one isn't in the list yet. <a href="/guides/what-is-blocked-in-china.html">See the full blocked list</a>.</p>
      <noscript><p class="hint">The checker needs JavaScript, but every verdict is in the tables below.</p></noscript>
    </div>
    <div id="results" aria-live="polite"></div>

    <h2>Every app <span class="accent">we check</span></h2>
    <p>Of the {COUNT} apps below, {NUM['blocked']} are blocked outright, {NUM['geo']} aren't offered in mainland China, {NUM['flaky']} are unreliable, {NUM['catch']} work with a catch, and {NUM['works']} work normally. Each name links to the full guide.</p>
{table()}

    <div class="callout"><p><strong>How this is built.</strong> Each verdict summarizes one of our guides and was last reviewed in {UPDATED}. These are not live network tests, and blocking changes, so test anything critical before you rely on it. Traveler's VPN sells a VPN, which is one fix for the blocked apps here. <a href="/guides/esim-or-vpn-for-china.html">A roaming eSIM is another</a>.</p></div>

    <h2>Common <span class="accent">questions</span></h2>
{faq_html()}

    <h2>Link to <span class="accent">this tool</span></h2>
    <p>Writing a China travel guide? Link your readers straight to the checker, no permission needed:</p>
    <pre class="snippet">&lt;a href="{URL}"&gt;Check which of your apps work in China&lt;/a&gt;</pre>

    <p class="related">Related guides: <a href="/guides/what-is-blocked-in-china.html">everything blocked in China</a> · <a href="/guides/china-pre-flight-checklist.html">the pre-flight checklist</a> · <a href="/guides/are-vpns-legal-in-china.html">are VPNs legal in China?</a> · <a href="/guides/best-vpn-for-china.html">best VPN for China</a></p>
  </article>

  <div class="cta-band">
    <h2>Blocked apps through a private server. <span class="accent">Local apps stay direct.</span></h2>
    <p class="sub">Traveler's VPN routes app by app, so WeChat, Alipay and Didi keep running at full speed while your blocked apps get through. Free 3-day trial, $9.99 for a 7-day trip, no account to make.</p>
    <a class="store-badge" href="https://apps.apple.com/us/app/travelers-vpn/id6764288591"><img src="/assets/app-store-badge.svg" alt="Download on the App Store"></a>
    <p class="meta">iPhone · iPad · Mac · <a href="/china-vpn/">How it works in China</a></p>
  </div>

{footer}

{jsonld()}

  <script type="application/json" id="checker-data">{data_json}</script>
{JS}
{tracker}</body>
</html>
'''
    os.makedirs('tools/china-app-checker', exist_ok=True)
    open('tools/china-app-checker/index.html', 'w').write(pre + body)
    print(f'wrote checker: {COUNT} apps {NUM}')


def og():
    from PIL import Image, ImageDraw, ImageFont
    W, H = 1200, 630
    img = Image.new('RGB', (W, H))
    for y in range(H):
        t = y / H
        img.paste(tuple(int(a + (b - a) * t) for a, b in zip((7, 18, 43), (11, 27, 61))), (0, y, W, y + 1))
    d = ImageDraw.Draw(img)
    fb = '/System/Library/Fonts/Supplemental/Arial Bold.ttf'
    d.rectangle([70, 88, 86, 542], fill='#7DE0F2')
    d.text((130, 120), 'CHECK YOURS.', font=ImageFont.truetype(fb, 124), fill='#7DE0F2')
    y = 320
    for line in ('Will my apps work', 'in China?'):
        d.text((130, y), line, font=ImageFont.truetype(fb, 58), fill='#F4F7FB')
        y += 72
    d.text((130, 530), f'travelersvpn.com/tools: {COUNT} apps, free, no signup',
           font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf', 26), fill='#9FB0D1')
    img.save(OG_PATH, optimize=True)
    print('made', OG_PATH)


if __name__ == '__main__':
    og() if '--og' in sys.argv else build()
