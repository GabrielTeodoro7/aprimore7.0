"""Build a static presentation from an explicit allowlist of files."""
import argparse
import re
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GITHUB = "https://github.com/GabrielTeodoro7/aprimore7.0"
CSS_PATH = "./assets/css/style.css"


class LandingCheck(HTMLParser):
    tags = set("html head meta title link body a header span nav main section div p h1 article h2 h3 strong small footer".split())

    def __init__(self):
        super().__init__()
        self.ids = set()
        self.targets = set()
        self.stylesheets = 0

    def handle_starttag(self, tag, attrs):
        if tag not in self.tags:
            raise ValueError(f"Unexpected HTML element: {tag}")
        fields = {}
        for name, value in attrs:
            if not (name in {
                "id", "class", "lang", "charset", "name", "content",
                "rel", "href", "tabindex", "role"
            } or name.startswith("aria-")):
                raise ValueError(f"Unexpected attribute: {name}")
            if name in fields:
                raise ValueError(f"Repeated attribute: {name}")
            fields[name] = value
        if tag == "meta" and "charset" not in fields and fields.get("name") not in {
            "viewport", "theme-color", "description"
        }:
            raise ValueError("Only known metadata are allowed")
        if "id" in fields:
            element_id = fields["id"]
            if not element_id or element_id in self.ids:
                raise ValueError(f"Missing or repeated ID: {element_id}")
            self.ids.add(element_id)
        if tag == "link":
            if fields != {"rel": "stylesheet", "href": CSS_PATH}:
                raise ValueError("Only the packaged stylesheet is allowed")
            self.stylesheets += 1
        if tag == "a":
            href = fields.get("href") or ""
            if href.startswith("#") and len(href) > 1:
                self.targets.add(href[1:])
            elif href != GITHUB:
                raise ValueError(f"Unexpected destination: {href}")


def validate(html, css):
    parser = LandingCheck()
    parser.feed(html)
    parser.close()
    if parser.stylesheets != 1:
        raise ValueError("The landing must include one stylesheet")
    if "conteudo-principal" not in parser.targets or parser.targets - parser.ids:
        raise ValueError("The skip link and all internal destinations must resolve")
    if re.search(r"@import\b|url\s*\(|image-set\s*\(", css, re.IGNORECASE):
        raise ValueError("The shared stylesheet must be self-contained")


def build(output=None):
    html = (ROOT / "landing/index.html").read_text(encoding="utf-8")
    css = (ROOT / "frontend/assets/css/style.css").read_text(encoding="utf-8")
    validate(html, css)
    if output is None:
        return
    output.mkdir(parents=True, exist_ok=False)
    style = output / "assets/css/style.css"
    style.parent.mkdir(parents=True)
    style.write_text(css, encoding="utf-8")
    (output / "index.html").write_text(html, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--output", type=Path, help="New, nonexistent output directory")
    args = parser.parse_args()
    build(args.output)
