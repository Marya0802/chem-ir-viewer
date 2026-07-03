import numpy as np
from scipy.signal import find_peaks


def absorbance_to_transmittance(values):
    """Converts absorbance-style y-values to transmittance-style."""
    return [10 ** (-v) for v in values]


def find_ir_peaks(wavenumbers, transmittance, prominence=0.05, distance=5):
    """
    Finds peaks (dips) in a transmittance spectrum.
    Note: in transmittance, absorption peaks are DIPS, so we search
    for peaks in the *inverted* signal.
    Returns: list of (wavenumber, transmittance) tuples for each peak found.
    """
    inverted = [1 - t for t in transmittance]
    peak_indices, _ = find_peaks(inverted, prominence=prominence, distance=distance)

    results = []
    for i in peak_indices:
        results.append((wavenumbers[i], transmittance[i]))
    return results


def interpolate_to_match(x_reference, x_new, y_new):
    """
    Interpolates a user-supplied spectrum (x_new, y_new) onto the
    same x-axis (wavenumber grid) as x_reference, so lengths match.
    """
    order = np.argsort(x_new)
    x_sorted = np.array(x_new)[order]
    y_sorted = np.array(y_new)[order]
    return np.interp(x_reference, x_sorted, y_sorted)