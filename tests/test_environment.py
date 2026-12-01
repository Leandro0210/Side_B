"""Pruebas del lock y del diagnóstico, sin instalar paquetes."""
import copy
import unittest
from unittest.mock import patch
from side_b_environment import ROOT, LOCK, reference, load_lock, parse_lock, evaluate, markdown
from app_gradio import _environment_diagnostic


class EnvironmentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ref=reference()
        cls.linux,_=load_lock(system="linux")
        cls.windows,_=load_lock(system="win32")
        cls.runtime={"python":"3.12.16","implementation":"CPython","system":"linux",
                     "os":"Linux","os_release":"test","architecture":"x86_64","bits":64,"virtual_environment":True}

    def test_lock_matches_reference_and_windows_marker(self):
        self.assertEqual(len(self.linux),67)
        self.assertEqual(self.linux,self.ref["common_packages"])
        self.assertEqual(self.windows,{**self.linux,"colorama":"0.4.6"})
        self.assertEqual(self.linux["numpy"],"2.5.5")
        self.assertEqual(self.linux["scikit-learn"],"1.9.1")

    def test_reject_unpinned_or_duplicate_requirement(self):
        content=(ROOT/LOCK).read_text(encoding="utf-8")
        for bad in ("numpy>=1","numpy==2.0","extra==1.0 ; os_name == 'nt'"):
            with self.assertRaises(ValueError):
                parse_lock(content+"\n"+bad,"linux")

    def test_exact_versions_and_bootstrap(self):
        result=evaluate(self.linux,{**self.linux,"pip":"25.0"},self.runtime,self.ref,True)
        self.assertTrue(result["passed"])
        self.assertEqual(result["matched_count"],len(self.linux))
        self.assertEqual(result["bootstrap"],{"pip":"25.0"})

    def test_missing_changed_and_extra_package(self):
        actual=dict(self.linux)
        actual.pop("numpy")
        actual["pandas"]="0.0"
        actual["extra-test"]="1.0"
        result=evaluate(self.linux,actual,self.runtime,self.ref)
        self.assertFalse(result["passed"])
        self.assertEqual(result["missing"],["numpy"])
        self.assertEqual(result["mismatches"],[{"name":"pandas","expected":self.linux["pandas"],"actual":"0.0"}])
        self.assertEqual(result["extras"],["extra-test"])

    def test_python_patch_warning_or_failure(self):
        runtime=dict(self.runtime,python="3.12.9")
        self.assertTrue(evaluate(self.linux,self.linux,runtime,self.ref)["passed"])
        self.assertTrue(evaluate(self.linux,self.linux,runtime,self.ref)["warnings"])
        self.assertFalse(evaluate(self.linux,self.linux,runtime,self.ref,True)["passed"])

    def test_wrong_platform_architecture_or_isolation(self):
        for change in (dict(python="3.13.1"),dict(system="darwin"),dict(bits=32),
                       dict(architecture="arm64"),dict(virtual_environment=False),dict(implementation="PyPy")):
            self.assertFalse(evaluate(self.linux,self.linux,dict(self.runtime,**change),self.ref)["passed"])

    def test_windows_required_and_linux_extra(self):
        runtime=dict(self.runtime,system="win32",os="Windows",architecture="AMD64")
        self.assertTrue(evaluate(self.windows,self.windows,runtime,self.ref)["passed"])
        self.assertFalse(evaluate(self.windows,self.linux,runtime,self.ref)["passed"])
        self.assertFalse(evaluate(self.linux,self.windows,self.runtime,self.ref)["passed"])

    def test_ui_report(self):
        result=evaluate(self.linux,self.linux,self.runtime,self.ref)
        self.assertIn("COMPATIBLE",markdown(result))
        with patch("app_gradio.build_environment_report",return_value=result):
            note,table=_environment_diagnostic()
        self.assertIn("COMPATIBLE",note)
        self.assertEqual(len(table),len(self.linux))


if __name__=="__main__":
    unittest.main()
