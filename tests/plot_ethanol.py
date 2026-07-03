import sys
import os
import matplotlib.pyplot as plt

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from data_sources.pubchem import get_properties
from data_sources.nist import get_spectra

props = get_properties("ethanol")
cas = props["CAS identifier"]
wavenumbers, absorbance = get_spectra(cas)

import numpy as np

# Convert absorbance-style values to transmittance
transmittance = [10 ** (-a) for a in absorbance]

plt.plot(wavenumbers, transmittance)
plt.xlabel("Wavenumber (cm-1)")
plt.ylabel("Transmittance")
plt.title(f"IR spectrum of ethanol (CAS {cas})")
plt.gca().invert_xaxis()
plt.show()