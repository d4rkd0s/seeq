#!/usr/bin/env python3
"""The Bash syntax check in `make test` must cover every script, not just the first.

`bash -n a b c` parses only `a`; the rest become its arguments. The gate used that
form, so a broken bin/seeq or bin/rx-loop.sh passed. These tests run the real
Makefile in a temp tree of stub files, break one script at a time, and expect
`make test` to fail and name it. Nothing in the real bin/ is run or modified.
"""
import glob
import os
import re
import shutil
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAKEFILE = os.path.join(ROOT, "Makefile")
SCRIPTS = sorted(os.path.relpath(p, ROOT)
                 for p in glob.glob(os.path.join(ROOT, "bin", "*.sh")))
SCRIPTS += ["bin/coa", "bin/seeq"]


class TestBashSyntaxGate(unittest.TestCase):
    def setUp(self):
        self.tree = tempfile.mkdtemp(prefix="seeq-gate-")
        self.addCleanup(shutil.rmtree, self.tree, ignore_errors=True)
        shutil.copy(MAKEFILE, self.tree)
        with open(MAKEFILE) as f:
            suites = re.findall(r"^\tpython3 (tools/\S+\.py)$", f.read(), re.M)
        self.assertTrue(suites, "no suites found in the Makefile")
        for rel in suites + ["bin/stub.py"]:
            self.write(rel, "")
        for rel in SCRIPTS:
            self.write(rel, "#!/usr/bin/env bash\ntrue\n")

    def write(self, rel, text):
        path = os.path.join(self.tree, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(text)

    def make_test(self):
        # Drop the outer make's flags (`make -i test` would hide the failure).
        env = {k: v for k, v in os.environ.items()
               if k not in ("MAKEFLAGS", "MFLAGS", "MAKELEVEL", "GNUMAKEFLAGS")}
        return subprocess.run(["make", "test"], cwd=self.tree, env=env,
                              capture_output=True, text=True, timeout=60)

    def test_valid_scripts_pass(self):
        r = self.make_test()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_a_broken_script_fails_the_gate_wherever_it_is_listed(self):
        for rel in SCRIPTS:
            with self.subTest(script=rel):
                self.write(rel, "#!/usr/bin/env bash\nif then\n")
                r = self.make_test()
                self.write(rel, "#!/usr/bin/env bash\ntrue\n")
                self.assertNotEqual(r.returncode, 0, f"broken {rel} passed make test")
                self.assertIn(f"{rel}: line", r.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
