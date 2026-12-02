import importlib.util
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location('pilot', Path(__file__).resolve().parents[1]/'scripts/analyze_pilot.py')
pilot = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pilot)


class PilotTests(unittest.TestCase):
    def test_constant_signal(self):
        rows = [(float(i), 2., -3., -1.) for i in range(6)]
        report = pilot.analyze(rows, dt=1, start=0, end=5, intervals=(1, 2))
        self.assertTrue(all(r['mean_relative_error'] == 0 and r['peak_relative_miss'] == 0 for r in report['results']))

    def test_known_missed_pulse(self):
        rows = [(float(i), 10. if i == 1 else 1., 0., 0.) for i in range(5)]
        results = pilot.analyze(rows, dt=1, start=0, end=4, intervals=(1, 2))['results']
        self.assertEqual(results[0]['peak_relative_miss'], 0)
        self.assertAlmostEqual(results[1]['peak_relative_miss'], 0.9)

    def test_sparse_reference_rejected(self):
        with self.assertRaisesRegex(ValueError, 'every integration step'):
            pilot.analyze([(0., 1., 0., 0.), (2., 1., 0., 0.)], dt=1, start=0, end=2, intervals=(1,))

    def test_nonfinite_input_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'bad.txt'
            path.write_text('0 nan 0 0\n')
            with self.assertRaisesRegex(ValueError, 'finite'):
                pilot.read_stdout(path)


if __name__ == '__main__':
    unittest.main()
