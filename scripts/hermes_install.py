#!/usr/bin/env python3
"""Install NEOs kit skills into the Hermes Agent skill directory.

Copies each selected skill (SKILL.md + references/ + scripts/) into
<hermes-skills>/neos-kit/<name>/ and rewrites the YAML frontmatter
`description:` to Hermes' required format: <=60 chars, "Use when <trigger>. <behavior>.".

Bodies, references and scripts are copied untouched. Idempotent (overwrites).

Usage:
  python scripts/hermes_install.py --dry-run start-here ha-backend
  python scripts/hermes_install.py start-here ha-backend design-language
  python scripts/hermes_install.py --all
"""
import argparse
import os
import re
import shutil
import sys

KIT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILLS_DIR = os.path.join(KIT_ROOT, "skills")
DEFAULT_DEST = r"C:\Users\kevin\AppData\Local\hermes\skills\neos-kit"

# Hermes-format descriptions (<=60 chars, "Use when ..."). One per kit skill.
DESCR = {
    "start-here": "Use when starting NEOs kit work: inventory, report, plan.",
    "ha-backend": "Use when building NEOs kit HA backend: entities, scripts.",
    "expo-phone-tablet": "Use when building the NEOs kit phone/tablet app (Expo).",
    "watch-widgets": "Use when building NEOs kit watch app and widgets.",
    "apple-swift-shared": "Use when building NEOs kit macOS SwiftUI app code.",
    "appletv-app": "Use when building the NEOs kit Apple TV app (tvOS).",
    "cameras-protect": "Use when adding UniFi Protect cameras to NEOs kit apps.",
    "server-services": "Use when setting up home-server services for NEOs kit.",
    "garage-auto-open": "Use when automating garage-open on arrival, NEOs kit.",
    "tesla": "Use when wiring a Tesla into NEOs kit apps.",
    "design-language": "Use when designing any NEOs kit screen, card or control.",
    "verify-on-device": "Use when verifying a NEOs kit build on a real device.",
}


def all_skills():
    return sorted(
        d for d in os.listdir(SKILLS_DIR)
        if os.path.isdir(os.path.join(SKILLS_DIR, d))
    )


def rewrite_frontmatter(text: str, name: str, desc: str) -> str:
    """Replace the description block in YAML frontmatter with a single line."""
    if not text.startswith("---"):
        raise ValueError(f"{name}: no frontmatter")
    end = text.index("\n---", 3)
    fm, body = text[3:end], text[end:]
    lines = fm.splitlines()
    out, i = [], 0
    while i < len(lines):
        line = lines[i]
        if re.match(r"^description\s*:", line):
            out.append(f"description: {desc}")
            i += 1
            # skip block-scalar continuation (>- / | / |_) and indented lines
            scalar = line.split(":", 1)[1].strip()
            if scalar in (">", ">-", "|", "|-", ">+", "|+"):
                while i < len(lines) and (lines[i].startswith((" ", "\t")) or not lines[i].strip()):
                    i += 1
                continue
            continue
        out.append(line)
        i += 1
    if not any(l.startswith("description:") for l in out):
        raise ValueError(f"{name}: no description key in frontmatter")
    return "---\n" + "\n".join(out) + "\n" + body


def install(name: str, dest_root: str, dry: bool) -> str:
    src = os.path.join(SKILLS_DIR, name)
    if not os.path.isdir(src):
        return f"FAIL {name}: no such skill (have: {', '.join(all_skills())})"
    if name not in DESCR:
        return f"FAIL {name}: no Hermes description mapping in this script"
    desc = DESCR[name]
    if len(desc) > 60:
        return f"FAIL {name}: description {len(desc)} chars > 60"
    skill_md = os.path.join(src, "SKILL.md")
    if not os.path.isfile(skill_md):
        return f"FAIL {name}: no SKILL.md"
    text = open(skill_md, encoding="utf-8").read()
    try:
        new_text = rewrite_frontmatter(text, name, desc)
    except ValueError as e:
        return f"FAIL {e}"
    dest = os.path.join(dest_root, name)
    if dry:
        return f"DRY  {name}: {len(os.listdir(src))} top-level entries -> {dest} (desc {len(desc)}c)"
    os.makedirs(dest_root, exist_ok=True)
    if os.path.isdir(dest):
        shutil.rmtree(dest)
    shutil.copytree(src, dest)
    open(os.path.join(dest, "SKILL.md"), "w", encoding="utf-8").write(new_text)
    n = sum(len(f) for _, _, f in os.walk(dest))
    return f"OK   {name}: {n} files -> {dest}"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("skills", nargs="*", help="skill names to install")
    ap.add_argument("--all", action="store_true", help="install every kit skill")
    ap.add_argument("--dest", default=DEFAULT_DEST, help="Hermes skills root (default: %(default)s)")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    names = all_skills() if args.all else args.skills
    if not names:
        ap.print_help()
        sys.exit(1)
    fails = 0
    for name in names:
        msg = install(name, args.dest, args.dry_run)
        print(msg)
        fails += msg.startswith("FAIL")
    print(f"\n{len(names) - fails}/{len(names)} installed" + (" (dry run)" if args.dry_run else ""))
    if not args.dry_run and names:
        print("Restart the Hermes gateway / start a new session so the skill index refreshes.")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
