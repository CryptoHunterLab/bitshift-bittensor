import json
import tempfile
import unittest
from pathlib import Path
from bitshift.scanner import scan,scan_python,scan_dependencies
from bitshift.report import html_report
from bitshift.rules import READS,MUTATIONS,GRAPH_FIELDS

class StaticTests(unittest.TestCase):
    def symbols(self,code):return [f.symbol for f in scan_python(code,"fixture.py")]
    def test_all_reads(self):
        for name in READS:
            with self.subTest(name=name):self.assertIn(name,self.symbols("import bittensor as bt\ns=bt.Subtensor()\ns."+name+"()"))
    def test_all_mutations(self):
        for name in MUTATIONS:
            with self.subTest(name=name):
                found=scan_python("import bittensor as bt\ns=bt.Subtensor()\ns."+name+"()","x.py")
                self.assertEqual(len(found),1);self.assertEqual(found[0].severity,"critical")
    def test_graph_fields(self):
        for name in GRAPH_FIELDS:
            with self.subTest(name=name):self.assertIn(name,self.symbols(f"import bittensor as bt\ns=bt.Subtensor()\ng=s.metagraph(1)\ng.{name}"))
    def test_direct_import(self):
        self.assertIn("get_balance",self.symbols("from bittensor import Subtensor as ST\nclient=ST()\nclient.get_balance('x')"))
    def test_alias_propagates(self):
        self.assertIn("get_balance",self.symbols("import bittensor as b\na=b.Subtensor()\nz=a\nz.get_balance('a')"))
    def test_async_with(self):
        result=self.symbols("import bittensor as b\nasync def f():\n async with b.AsyncSubtensor() as sub:\n  await sub.get_balance('x')")
        self.assertEqual(set(result),{"AsyncSubtensor","get_balance"})
    def test_unrelated_name(self):
        self.assertEqual(self.symbols("my.get_balance('foo')"),[])
    def test_function_shadow(self):
        self.assertEqual(self.symbols("import bittensor as bt\ns=bt.Subtensor()\ndef fn(s):\n s.get_balance('x')"),[])
    def test_modern_namespace(self):
        self.assertEqual(self.symbols("import bittensor as bt\ns=bt.Subtensor()\ns.subnets.all()\ns.balances.get('x')"),[])
    def test_modern_graph(self):
        self.assertEqual(self.symbols("import bittensor as bt\ns=bt.Subtensor()\ng=s.subnets.metagraph(1)\ng.neuron(1)"),[])
    def test_reassigned_alias(self):
        self.assertEqual(self.symbols("import bittensor as bt\ns=bt.Subtensor()\ns=other\ns.get_balance('x')"),[])
    def test_python_local_shadow(self):
        self.assertEqual(self.symbols("import bittensor as bt\ns=bt.Subtensor()\ndef fn():\n s.get_balance('x')\n s=other"),[])
    def test_branch_uncertainty(self):
        code="import bittensor as bt\ns=bt.Subtensor()\nif unknown:\n s=other\ns.get_balance('x')"
        self.assertEqual(self.symbols(code),[])
    def test_branch_agreement(self):
        code="import bittensor as bt\nif unknown:\n s=bt.Subtensor()\nelse:\n s=bt.Subtensor()\ns.get_balance('x')"
        self.assertIn("get_balance",self.symbols(code))
    def test_loop_shadow(self):
        code="import bittensor as bt\ns=bt.Subtensor()\nfor s in something:\n s.get_balance('x')"
        self.assertEqual(self.symbols(code),[])
    def test_do_not_execute(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);(p/"main.py").write_text("raise RuntimeError('never run')\nimport bittensor as bt\ns=bt.Subtensor()\ns.get_balance('x')")
            self.assertEqual(scan(p)["summary"]["high"],1)
    def test_pin(self):
        findings=scan_dependencies("bittensor<11\nbittensor~=10.0\nbittensor==10.*\nbittensor>=11\nbittensor-cli\nbittensor-wallet\nrequests","requirements.txt")
        self.assertEqual(len(findings),5)
    def test_toml_array(self):
        self.assertEqual(len(scan_dependencies('dependencies = ["bittensor<11", "requests"]',"pyproject.toml")),1)
    def test_parse_errors(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);(p/"invalid.py").write_text("def (")
            self.assertEqual(scan(p)["skipped"][0]["reason"],"SyntaxError")
    def test_private_dirs_and_symlinks(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);(p/".venv").mkdir()
            s="import bittensor as b\nx=b.Subtensor()\nx.get_balance('x')"
            (p/".venv"/"ignore.py").write_text(s);(p/"public.py").write_text(s)
            (p/"link.py").symlink_to(p/"public.py")
            self.assertEqual(scan(p)["files_scanned"],1)
    def test_report_escapes_html(self):
        report={"summary":{"critical":0,"high":1,"medium":0},"files_scanned":1,"findings":[{"severity":"high","path":"<script>.py","line":1,"symbol":"x","group":"read_api","hint":"<img>"}],"skipped":[]}
        out=html_report(report)
        self.assertIn("&lt;script&gt;",out);self.assertNotIn("<script>",out);self.assertNotIn("<img>",out)
    def test_no_raw_source_in_report(self):
        report=scan_python("import bittensor as b\nx=b.Subtensor()\nx.get_balance('SECRET_SENTINEL')","x.py")
        self.assertNotIn("SECRET_SENTINEL",str(report))
    def test_determinism(self):
        report=scan(Path("examples/legacy_project"))
        self.assertEqual(report,scan(Path("examples/legacy_project")))
if __name__=="__main__":unittest.main()
