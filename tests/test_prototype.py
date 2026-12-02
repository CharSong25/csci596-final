import importlib.util
from pathlib import Path
import unittest
import numpy as np

spec=importlib.util.spec_from_file_location('prototype',Path(__file__).resolve().parents[1]/'scripts/run_prototype.py')
module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)


class PrototypeTests(unittest.TestCase):
    def test_constant_energy_zero_error(self):
        metrics=module.evaluate(np.ones((11,2)),2,2,1)
        self.assertEqual(metrics['nrmse'],0)
        self.assertEqual(metrics['peak_miss_p90'],0)

    def test_peak_miss_and_hold_match_known_answer(self):
        data=np.array([[1.],[5.],[1.],[1.],[1.]])
        result=module.evaluate(data,0,2,0)
        self.assertAlmostEqual(result['peak_miss_median'],0.8)
        expected=np.sqrt(16/5)/data.std()
        self.assertAlmostEqual(result['nrmse'],expected)

    def test_offset_changes_selected_peak(self):
        data=np.array([[1.],[5.],[1.],[1.],[1.]])
        result=module.evaluate(data,1,2,1)
        self.assertEqual(result['peak_miss_p90'],0)

    def test_empty_sampling_window_rejected(self):
        with self.assertRaises(ValueError):
            module.evaluate(np.ones((5,1)),4,10,0)


if __name__=='__main__':
    unittest.main()
