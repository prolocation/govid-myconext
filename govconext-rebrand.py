#!/usr/bin/env python3
"""
govconext / govroam rebrand of the user-visible texts of OpenConext-myconext.

Run from the repository root on a pristine upstream checkout:

    python3 govconext-rebrand.py

It rewrites
  * the locale files of account-gui, myconext-gui and servicedesk-gui
    (only string *values*, never the keys, so I18n lookups keep working)
  * the mail templates and subjects.json of myconext-server
    (mustache tags like {{mySURFconextURL}} / {{> footer_en.html}} are left alone)
  * the SMS templates of myconext-server

The script is idempotent: running it twice gives the same result.
"""
import glob
import re
import sys

PRIVACY = "https://govroam.nl/stichting-govroam/privacy/"
TERMS = "https://govroam.nl/aansluiten/voorwaarden/"
WHAT_IS = "https://govroam.nl/govconext-veiligheid-gebruiksgemak/"
SUPPORT_WIKI = "https://wiki.support.govroam.nl/wiki/spaces/govconext/overview"
SUPPORT_MAIL = "ondersteuning@govroam.nl"

# Ordered (regex, replacement) rules, applied to user-visible text only.
TEXT_RULES = [
    # eduid.nl links that move to govroam.nl
    (r"https://eduid\.nl/(privacy-policy|privacy_policy|privacyverklaring|privacy)/?", PRIVACY),
    (r"https://eduid\.nl/(terms-of-use|gebruiksvoorwaarden)/?", TERMS),
    (r"https://eduid\.nl/(?=[\"'\s<]|$)", WHAT_IS),
    # support mail address
    (r"help@(eduid|govid)\.nl", SUPPORT_MAIL),
    # every other eduid.nl host -> govid.nl (www., mijn., /help, /security)
    (r"eduid\.nl", "govid.nl"),
    # SURFconext servicedesk links (servicedesk-gui)
    (r"https://support\.surfconext\.nl/terms-(en|nl)", TERMS),
    (r"https://support\.surfconext\.nl/privacy-(en|nl)", PRIVACY),
    (r"https://support\.surfconext\.nl/servicedesk-(en|nl)", SUPPORT_WIKI),
    (r"servicedesk@surf\.nl>?", SUPPORT_MAIL),
    # Names
    (r"SURFconext", "govconext"),
    (r"eduID", "govID"),
    (r"eduid-account", "govID-account"),
    # upstream typo, fixed while we are here
    (r"govIDto log in", "govID to log in"),
]

# Locale keys that get a completely new value.
KEY_OVERRIDES = {
    "en": {
        "PoweredBy": "Offered by govroam, based on software by",
        "surfLink": "https://govroam.nl",
    },
    "nl": {
        "PoweredBy": "Aangeboden door govroam, o.b.v. software van",
        "surfLink": "https://govroam.nl",
    },
}


SUPPORT_NAME = {"en": "govroam support", "nl": "govroam ondersteuning"}


def rebrand_text(text, lang="en"):
    for pattern, replacement in TEXT_RULES:
        text = re.sub(pattern, replacement, text)
    return text.replace("SURF ServiceDesk", SUPPORT_NAME[lang])


# A JS string literal ("..." or '...') followed by an optional ':' (then it is a key).
JS_STRING = re.compile(r"""("(?:[^"\\\n]|\\.)*"|'(?:[^'\\\n]|\\.)*')(\s*:)?""")
KEY_BEFORE = re.compile(r"""(?:"([^"\n]+)"|'([^'\n]+)'|\b([A-Za-z_]\w*))\s*:\s*\Z""")


def rebrand_locale(path, lang):
    src = open(path, encoding="utf-8").read()
    overrides = KEY_OVERRIDES[lang]
    out = []
    pos = 0
    for m in JS_STRING.finditer(src):
        out.append(src[pos:m.start()])
        pos = m.end()
        literal, colon = m.group(1), m.group(2)
        if colon:
            # a key: never touched
            out.append(m.group(0))
            continue
        quote, body = literal[0], literal[1:-1]
        # the key this value belongs to: "Key": / 'Key': / Key:
        key = KEY_BEFORE.search(src, max(0, m.start() - 200), m.start())
        key = key and (key.group(1) or key.group(2) or key.group(3))
        body = overrides[key] if key in overrides else rebrand_text(body, lang)
        out.append(quote + body + quote)
    out.append(src[pos:])
    write_if_changed(path, src, "".join(out))


MUSTACHE = re.compile(r"\{\{[^}]*\}\}")


def rebrand_template(path):
    src = open(path, encoding="utf-8").read()
    parts = []
    pos = 0
    for m in MUSTACHE.finditer(src):
        parts.append(rebrand_text(src[pos:m.start()]))
        parts.append(m.group(0))
        pos = m.end()
    parts.append(rebrand_text(src[pos:]))
    new = "".join(parts)
    # "Powered by SURF" footers
    new = re.sub(r"Powered by(\s*<a class=\"external\"\s*href=\"https://surf\.nl/en\")",
                 r"Offered by govroam, based on software by\1", new)
    new = re.sub(r"Aangeboden door(\s*<a class=\"external\"\s*href=\"https://surf\.nl/\")",
                 r"Aangeboden door govroam, o.b.v. software van\1", new)
    new = new.replace("govID is powered by SURF.", "govID is offered by govroam, based on software by SURF.")
    new = new.replace("govID wordt je aangeboden door SURF.",
                      "govID wordt je aangeboden door govroam, o.b.v. software van SURF.")
    write_if_changed(path, src, new)


def write_if_changed(path, old, new):
    if old != new:
        open(path, "w", encoding="utf-8").write(new)
        print("rebranded", path)


def main():
    for app in ("account-gui", "myconext-gui", "servicedesk-gui"):
        for lang in ("en", "nl"):
            rebrand_locale(f"{app}/src/locale/{lang}.js", lang)
    templates = sorted(glob.glob("myconext-server/src/main/resources/mail_templates/*"))
    templates += sorted(glob.glob("myconext-server/src/main/resources/sms/*.txt"))
    if not templates:
        sys.exit("run this from the root of the myconext repository")
    for path in templates:
        rebrand_template(path)


if __name__ == "__main__":
    main()
