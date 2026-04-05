"""Package the market-regime skill into dist/market-regime.skill (ZIP)."""
import pathlib
import zipfile

ROOT = pathlib.Path(__file__).parent.parent
skill_file = ROOT / "dist" / "market-regime.skill"
skill_file.parent.mkdir(exist_ok=True)

root_files = ["SKILL.md", ".env.example", "README.md", "pyproject.toml", "requirements.txt"]
include_dirs = ["scripts", "assets"]
skip_scripts = {"package_skill.py"}

with zipfile.ZipFile(skill_file, "w", zipfile.ZIP_DEFLATED) as zf:
    for f in root_files:
        p = ROOT / f
        if p.exists():
            zf.write(p, f"market-regime/{f}")
    for d in include_dirs:
        for p in (ROOT / d).rglob("*"):
            if (
                p.is_file()
                and "__pycache__" not in str(p)
                and p.suffix != ".pyc"
                and p.name not in skip_scripts
            ):
                zf.write(p, f"market-regime/{p.relative_to(ROOT)}")

print("Contenu:")
with zipfile.ZipFile(skill_file) as zf:
    for n in sorted(zf.namelist()):
        print(f"  {n}")
print(f"\nPackage: {skill_file}  ({skill_file.stat().st_size / 1024:.1f} KB)")
