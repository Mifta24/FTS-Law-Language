import json
import re
import time
import urllib.parse
import urllib.request

import polib

PO_PATH = r"c:\\Users\\62838\\Downloads\\Languages FTS LAW\\fts-law-zh_CN.po"
MAX_RETRIES = 3

PROTECT_PATTERNS = [
    r"<[^>]+>",                 # HTML tags
    r"&[a-zA-Z0-9#]+;",         # HTML entities
    r"%\d*\$?[sdfox]",         # printf placeholders
    r"%%",                      # escaped percent
    r"\{\{[^}]+\}\}",        # template placeholders
    r"\$\{[^}]+\}",           # template placeholders
]


def protect_text(text):
    placeholders = []

    def repl(match):
        idx = len(placeholders)
        token = f"__PH_{idx}__"
        placeholders.append(match.group(0))
        return token

    protected = text
    for pattern in PROTECT_PATTERNS:
        protected = re.sub(pattern, repl, protected)
    return protected, placeholders


def unprotect_text(text, placeholders):
    restored = text
    for idx, original in enumerate(placeholders):
        restored = restored.replace(f"__PH_{idx}__", original)
    return restored


def google_translate(text, source="en", target="zh-CN"):
    params = {
        "client": "gtx",
        "sl": source,
        "tl": target,
        "dt": "t",
        "q": text,
    }
    url = "https://translate.googleapis.com/translate_a/single?" + urllib.parse.urlencode(params)

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            with urllib.request.urlopen(url, timeout=15) as response:
                raw = response.read().decode("utf-8")
            parsed = json.loads(raw)
            parts = parsed[0] if parsed and parsed[0] else []
            translated = "".join(part[0] for part in parts if part and len(part) > 0)
            return translated or text
        except Exception:
            if attempt == MAX_RETRIES:
                return text
            time.sleep(1.5 * attempt)


def needs_translation(entry):
    if entry.obsolete:
        return False
    if entry.msgstr:
        return False
    msgid = (entry.msgid or "").strip()
    if not msgid:
        return False
    return True


def main():
    po = polib.pofile(PO_PATH)
    targets = [e for e in po if needs_translation(e)]
    print(f"Entries to translate: {len(targets)}")

    translated_count = 0

    for idx, entry in enumerate(targets, start=1):
        protected, placeholders = protect_text(entry.msgid)
        translated_text = google_translate(protected, source="en", target="zh-CN")
        restored = unprotect_text(translated_text, placeholders)
        entry.msgstr = restored
        translated_count += 1

        if idx % 50 == 0:
            print(f"Progress: {idx}/{len(targets)}")

    po.metadata["PO-Revision-Date"] = time.strftime("%Y-%m-%d %H:%M+0000", time.gmtime())
    po.save(PO_PATH)

    remaining = sum(1 for e in po if needs_translation(e))
    print(f"Translated entries: {translated_count}")
    print(f"Remaining untranslated entries: {remaining}")


if __name__ == "__main__":
    main()
