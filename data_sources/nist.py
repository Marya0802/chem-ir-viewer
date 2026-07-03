# Third-party imports
import numpy as np
import requests
from bs4 import BeautifulSoup

# Here we define the base URL for the NIST Chemistry WebBook that we will use to retrieve IR spectra
BASE = 'https://webbook.nist.gov'


class SpectrumNotFoundError(Exception):
    '''Raised when NIST has no IR spectrum for the requested compound.'''


def get_spectra(CAS, index=0):
    '''This function accesses the NIST Chemistry WebBook to retrieve the IR spectrum of a chemical.'''

    fCAS = 'C' + CAS.replace('-', '')

    url = (f'{BASE}/cgi/cbook.cgi?ID={fCAS}&Type=IR-SPEC&Index={index}')

    # Given the url variable, we make a GET request to the NIST WebBook and wait for a response for 10 seconds before timing out
    response = requests.get(url, timeout=10)

    if response.status_code == 404 or 'No IR spectrum' in response.text:
        raise SpectrumNotFoundError(f'No IR spectrum found for CAS identifier {CAS} at index {index}.')

    # If the GET request returns a generic HTTPError, this is raised as an error
    response.raise_for_status()

    # BeautifulSoup is a Python library that allows us to parse the content of HTML documents, in this case the HTML associated with the GET request we made
    soup = BeautifulSoup(response.text, 'html.parser')

    jcamp = None

    # The .find_all method looks for all instances of a HTML tag in the parsed HTML document - in this case, the 'a' tag refers to a hyperlink (i.e. we are looking through the content of all hyperlinks in the HTML document)
    for a in soup.find_all('a', href=True):
        if 'JCAMP' in a['href']:
            jcamp = a['href']
            break

    if jcamp is None:
        raise SpectrumNotFoundError(f'JCAMP-DX download link not found on page for {CAS}.')

    if jcamp.startswith('http'):
        jcamp = jcamp
    else:
        jcamp = BASE + jcamp

    # Given the url variable, we make a GET request to the NIST WebBook and wait for a response for 10 seconds before timing out
    response = requests.get(jcamp, timeout=10)

    # If the GET request returns a generic HTTPError, this is raised as an error
    response.raise_for_status()

    header = {}

    # The .splitlines() method splits the lines of text in the HTML document into an iterable list
    for line in response.text.splitlines():
        line = line.strip()
        if line.startswith('##XYDATA'):
            break
        if line.startswith('##') and '=' in line:
            key, _, value = line[2:].partition('=')
            header[key.strip().upper()] = value.strip()

    try:
        firstx = float(header['FIRSTX'])
        lastx = float(header['LASTX'])
        npoints = int(header['NPOINTS'])
        xfactor = float(header.get('XFACTOR', 1.0))
        yfactor = float(header.get('YFACTOR', 1.0))

    except KeyError as e:
        raise ValueError(f'Missing required JCAMP-DX header field: {e}') from e

    y = []
    in_block = False

    for line in response.text.splitlines():
        line = line.strip()

        if line.startswith('##XYDATA'):
            in_block = True
            continue

        if in_block:
            if line.startswith('##'):
                break
            if not line:
                continue

            tokens = line.split()
            if not tokens:
                continue
            for token in tokens[1:]:
                try:
                    y.append(float(token) * yfactor)
                except ValueError:
                    pass

    if len(y) != npoints:
        y = y[:npoints]

    wavenumbers = np.linspace(firstx * xfactor, lastx * xfactor, npoints)
    absorbance = y

    return wavenumbers, absorbance