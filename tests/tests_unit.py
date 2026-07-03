import sys
import os
import unittest

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from data_sources.pubchem import get_properties
from data_sources.nist import get_spectra
from processing.peaks import absorbance_to_transmittance, find_ir_peaks


class TestEthanol(unittest.TestCase):

    def test_properties_fetch(self):
        props = get_properties("ethanol")
        self.assertEqual(props["Molecular formula"], "C2H6O")
        self.assertEqual(props["CAS identifier"], "64-17-5")

    def test_spectrum_fetch(self):
        props = get_properties("ethanol")
        wavenumbers, absorbance = get_spectra(props["CAS identifier"])
        self.assertEqual(len(wavenumbers), len(absorbance))
        self.assertGreater(len(wavenumbers), 0)

    def test_transmittance_conversion(self):
        transmittance = absorbance_to_transmittance([0, 1, 2])
        self.assertAlmostEqual(transmittance[0], 1.0)
        self.assertAlmostEqual(transmittance[1], 0.1)

    def test_peak_finding_runs(self):
        props = get_properties("ethanol")
        wavenumbers, absorbance = get_spectra(props["CAS identifier"])
        transmittance = absorbance_to_transmittance(absorbance)
        peaks = find_ir_peaks(wavenumbers, transmittance)
        self.assertIsInstance(peaks, list)


if __name__ == "__main__":
    unittest.main()