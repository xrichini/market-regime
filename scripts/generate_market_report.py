from __future__ import annotations

import importlib
import subprocess
import argparse
from pathlib import Path
import sys


def _ensure_packages() -> None:
    """Auto-install required packages when running outside the project venv."""
    required = {
        "jinja2": "jinja2",
        "requests": "requests",
        "yfinance": "yfinance",
        "dotenv": "python-dotenv",
    }
    for module, package in required.items():
        try:
            importlib.import_module(module)
        except ImportError:
            print(f"[setup] Installing {package}...", file=sys.stderr)
            subprocess.check_call(
                [sys.executable, "-m", "pip", "install", package, "-q"],
                stdout=subprocess.DEVNULL,
            )


_ensure_packages()

from jinja2 import Environment, FileSystemLoader, select_autoescape  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Generate market regime snapshot and render a static HTML report."
        )
    )
    parser.add_argument(
        "--output",
        default="reports/market_overview_latest.html",
        help="Output HTML file path.",
    )
    parser.add_argument(
        "--print-html",
        action="store_true",
        help="Print rendered HTML to stdout at the end.",
    )
    return parser


def render_report(snapshot: dict, output_path: Path) -> None:
    template_dir = ROOT / "assets"
    template_name = "market_overview_report.html"
    template_path = template_dir / template_name
    if not template_path.exists():
        raise FileNotFoundError(f"Template not found: {template_path}")

    env = Environment(
        loader=FileSystemLoader(str(template_dir)),
        autoescape=select_autoescape(["html", "xml"]),
    )
    template = env.get_template(template_name)
    html = template.render(snapshot=snapshot, rows=snapshot.get("rows", []))
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(html, encoding="utf-8")


def main() -> int:
    from scripts.collectors import collect_market_data
    from scripts.scoring import build_snapshot

    args = build_parser().parse_args()

    data = collect_market_data()
    snapshot = build_snapshot(data)

    output_path = Path(args.output)
    render_report(snapshot, output_path)

    print(f"HTML report generated: {output_path}")
    if args.print_html:
        print("\n===== BEGIN RENDERED HTML =====")
        print(output_path.read_text(encoding="utf-8"))
        print("===== END RENDERED HTML =====")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
