"""Render the design-system previews locally, the way the artifact page does.

Compiles project/tokens.json into tokens.css (same layout the page compiles), then wraps every
components/<Comp>/preview.html with tokens.css and bundle.css into _local/ds_preview/<Comp>-<theme>.html.
Usage: python design/system/preview_local.py
"""
import json
from pathlib import Path

ROOT = Path(__file__).parent / "project"
OUT = Path(__file__).parents[2] / "_local" / "ds_preview"


def tokens_css(tokens: dict) -> str:
    themes = [t["id"] for t in tokens["color"]["themes"]]
    first = themes[0]
    per_theme = {t: [] for t in themes}
    for family in ("color", "shadow"):
        for tok in tokens.get(family, {}).get("tokens", []):
            value = tok["value"]
            for t in themes:
                v = value if isinstance(value, str) else value.get(t, value.get(first))
                per_theme[t].append(f"  --{tok['name']}: {v};")
    css = [f':root, [data-theme="{first}"] {{\n' + "\n".join(per_theme[first]) + "\n}"]
    for t in themes[1:]:
        css.append(f'[data-theme="{t}"] {{\n' + "\n".join(per_theme[t]) + "\n}")
    plain = []
    for family, body in tokens.items():
        if family in ("color", "shadow", "type") or not isinstance(body, dict) or "tokens" not in body:
            continue
        plain += [f"  --{tok['name']}: {tok['value']};" for tok in body["tokens"]]
    plain += [f"  --font-{key}: {stack};" for key, stack in tokens["type"]["families"].items()]
    css.append(":root {\n" + "\n".join(plain) + "\n}")
    for group in tokens["type"]["groups"]:
        for s in group["styles"]:
            fam = s.get("family", group["family"])
            css.append(f".{s['name']} {{ font-family: var(--font-{fam}); font-size: {s['fontSize']}; "
                       f"line-height: {s['lineHeight']}; font-weight: {s['fontWeight']}; "
                       f"letter-spacing: {s.get('letterSpacing', 'normal')}; }}")
    return "\n".join(css)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    css = tokens_css(json.loads((ROOT / "tokens.json").read_text(encoding="utf-8")))
    bundle = (ROOT / "components" / "bundle.css").read_text(encoding="utf-8")
    for preview in sorted((ROOT / "components").glob("*/preview.html")):
        body = preview.read_text(encoding="utf-8")
        for theme in ("light", "dark"):
            page = (f'<!doctype html><html data-theme="{theme}"><head><meta charset="utf-8">'
                    f"<style>{bundle}</style><style>{css}</style></head><body style=\"margin:0\">{body}</body></html>")
            (OUT / f"{preview.parent.name}-{theme}.html").write_text(page, encoding="utf-8")
    print("previews in", OUT)


if __name__ == "__main__":
    main()
