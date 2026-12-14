# Django Web-App Verification Patterns

Empirical, server-side verification for Django projects when browser tooling is
unavailable or when template/view/URL logic must be proven without a full browser
session. Complements the browser-only `dogfood` skill (which cannot exercise
authenticated GET/POST flows).

---

## 1. Authenticated smoke test (curl + manage.py shell)

Verifies protected routes render 200 for a logged-in user. Offline
`render_to_string` with an empty context and live `curl` that hits a 302 auth
redirect BOTH miss errors that only surface on a real authenticated render
(e.g. `NoReverseMatch` from a bad `{% url %}` tag).

```bash
# 1. Temp superuser (idempotent)
./venv/Scripts/python.exe manage.py shell -c "
from django.contrib.auth import get_user_model
U=get_user_model()
if not U.objects.filter(username='smoketest').exists():
    U.objects.create_superuser('smoketest','smoketest@example.com','SmokeTest123!')
print('user ready')
"

# 2. CSRF + login, persist cookie jar
rm -f cj.txt
CSRF=$(curl -s -c cj.txt http://127.0.0.1:8000/accounts/login/ | \
  grep -oP 'name="csrfmiddlewaretoken" value="\K[^"]+' | head -1)
curl -s -b cj.txt -c cj.txt -X POST http://127.0.0.1:8000/accounts/login/ \
  --data-urlencode "csrfmiddlewaretoken=$CSRF" \
  --data-urlencode "login=smoketest" \
  --data-urlencode "password=SmokeTest123!" -o /dev/null -w "login:%{http_code}\n"

# 3. Hit each protected route, assert 200
for p in profile artists ytmusic/history connect_ytmusic dashboard manage_criteria; do
  echo "$p/ -> $(curl -s -b cj.txt -o /dev/null -w '%{http_code}' http://127.0.0.1:8000/$p/)"
done

# 4. Cleanup
./venv/Scripts/python.exe manage.py shell -c "from django.contrib.auth import get_user_model; print(get_user_model().objects.filter(username='smoketest').delete())"
rm -f cj.txt
```

Runs in <5s, no JS execution, tests template rendering + view logic + URL
resolution together.

---

## 2. URL-name verification (kill `NoReverseMatch` before patching)

Never trust that a `{% url %}` name resolves just because a template uses it.
Programmatically check the resolved names:

```python
import os, django
os.environ['DJANGO_SETTINGS_MODULE']='music_tracker.settings'
django.setup()
from django.urls import get_resolver, reverse
names=set()
def walk(patterns, prefix=''):
    for p in patterns:
        if hasattr(p, 'url_patterns'):
            ns=p.namespace or ''
            walk(p.url_patterns, prefix+(ns+':') if ns else prefix)
        elif p.name:
            names.add(prefix+p.name)
walk(get_resolver().url_patterns)
for n in sorted(names):
    if 'spotify' in n or 'social' in n:
        print(repr(n))
for spec in ['spotify_login', 'socialaccount_login', 'socialaccount:login']:
    try: print('OK', spec, '->', reverse(spec))
    except Exception as e: print('ERR', spec, '->', type(e).__name__)
```

### allauth gotcha (verified, allauth 0.54.0)
With `allauth.socialaccount.providers.spotify` in `INSTALLED_APPS` and
`path('accounts/', include('allauth.urls'))`, the valid name is **`spotify_login`**
(resolves to `/accounts/spotify/login/`). **`socialaccount_login` does NOT
exist** — using it throws `NoReverseMatch` at template render. Fix the tag directly:
`{% url 'socialaccount_login' 'spotify' %}` → `{% url 'spotify_login' %}`.
`{% provider_login_url "spotify" %}` (requires `{% load socialaccount %}`) also
works and is process-aware. Prefer the minimal one-line reverse fix over
re-architecting the URLconf.

Other providers follow the same pattern: `google_login`/`google_callback`,
`github_login`/`github_callback`.

---

## 3. Template-tag unit render pitfall

When unit-testing a template tag with the Django template engine, pass a **dict**
context, not a `Context` object:

```python
from django.template import engines
out = engines['django'].from_string(
    '{% load socialaccount %}{% provider_login_url "spotify" %}'
).render({'request': req})   # dict, NOT Context(req)
```

Passing `Context(...)` raises `TypeError: context must be a dict rather than
Context.` — a test-harness artifact, not a template bug.

---

## 4. Live server-log traceback = source of truth

With `DEBUG=True`, Django logs full tracebacks. After triggering a request, tail
the log and read the traceback to localize the failure (template node lineage
vs view). Live HTTP probes surface real render errors that test-client runs can
hide behind unrelated harness failures (e.g. `DisallowedHost` when the test
client uses a non-`ALLOWED_HOSTS` host). `runserver` auto-reloads mix logs from
multiple runs — check the timestamp / Django version line to separate historical
from current 500s.

---

## 5. MoA/aggregator anti-pattern (ties to §11)

Reference/aggregator dumps often embed `write_file` / `patch` / `terminal` calls
as **plain text that LOOKS executed**. They are not. Before assuming a claimed
"skill created" or "file edited", `read_file` / `skill_view` the actual target to
confirm on-disk state. This session's `profile.html` was still broken on disk
despite a reference claiming it had been edited — only a real `read_file` proved it.

---

## 6. Pre-commit checklist: routes "verified"

- [ ] `manage.py check` passes
- [ ] All protected routes return 200 via authenticated curl smoke test (§1)
- [ ] No `NoReverseMatch` / 500 in server.log after the last change
- [ ] Every `{% url %}` name confirmed via resolver walk (§2)
- [ ] Static assets (CSS/JS) return 200
- [ ] Temp superuser + cookie jar cleaned up
