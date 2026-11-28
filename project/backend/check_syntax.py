"""Syntax-check all backend Python source files using ast.parse (no imports needed)."""
import ast
import os
import sys

ROOT = os.path.dirname(__file__)
APP = os.path.join(ROOT, "app")
TESTS = os.path.join(ROOT, "tests")

files_checked = 0
errors = []

for dirpath, dirnames, filenames in os.walk(APP):
    # Skip __pycache__
    dirnames[:] = [d for d in dirnames if d != "__pycache__"]
    for fn in filenames:
        if fn.endswith(".py"):
            path = os.path.join(dirpath, fn)
            try:
                with open(path, encoding="utf-8") as f:
                    source = f.read()
                ast.parse(source, filename=path)
                rel = os.path.relpath(path, ROOT)
                print(f"  OK  {rel}")
                files_checked += 1
            except SyntaxError as e:
                rel = os.path.relpath(path, ROOT)
                errors.append((rel, str(e)))
                print(f"  FAIL {rel}: {e}")

# Also check tests
for fn in os.listdir(TESTS):
    if fn.endswith(".py"):
        path = os.path.join(TESTS, fn)
        try:
            with open(path, encoding="utf-8") as f:
                source = f.read()
            ast.parse(source, filename=path)
            rel = os.path.relpath(path, ROOT)
            print(f"  OK  {rel}")
            files_checked += 1
        except SyntaxError as e:
            rel = os.path.relpath(path, ROOT)
            errors.append((rel, str(e)))
            print(f"  FAIL {rel}: {e}")

print(f"\n{'='*50}")
print(f"Checked {files_checked} files. Errors: {len(errors)}")
if errors:
    for f, e in errors:
        print(f"  ERROR in {f}: {e}")
    sys.exit(1)
else:
    print("All files are syntactically valid!")
