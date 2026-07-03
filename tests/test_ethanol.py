import sys
import os

# This lets Python find the data_sources package from inside tests/
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from data_sources.pubchem import get_properties, CompoundNotFoundError
from data_sources.nist import get_spectra, SpectrumNotFoundError

# Step A: fetch properties
props = get_properties("ethanol")
print("Properties:")
for key, value in props.items():
    print(f"  {key}: {value}")

# Step B: use the CAS number from props to fetch the spectrum
cas = props["CAS identifier"]
wavenumbers, absorbance = get_spectra(cas)

print(f"\nSpectrum fetched: {len(wavenumbers)} points")
print(f"Wavenumber range: {wavenumbers.min()} to {wavenumbers.max()}")
print(f"First few absorbance values: {absorbance[:5]}")