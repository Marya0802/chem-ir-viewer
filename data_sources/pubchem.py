# Built-in modules
import re
# Third-party imports
import requests

# Here we define the base URL for the PubChem PUG REST API that we will use to retrieve chemical properties
BASE = "https://pubchem.ncbi.nlm.nih.gov/rest/pug"

# Here we concatenate strings within a list that refer to the properties we want to extract
PROPERTIES = ",".join([
    "IUPACName",
    "MolecularFormula",
    "MolecularWeight",
    "CanonicalSMILES",
    "HBondDonorCount",
    "HBondAcceptorCount",
    "RotatableBondCount",
])


class CompoundNotFoundError(Exception):
    """Raised when PubChem cannot find the requested compound."""


def get_properties(name):
    '''This function accesses the PubChem PUG REST API to retrieve the properties of a chemical.'''

    url = f"{BASE}/compound/name/{requests.utils.quote(name)}/property/{PROPERTIES}/JSON"

    # Given the url variable, we make a GET request to the PubChem API and wait for a response for 10 seconds before timing out
    response = requests.get(url, timeout=10)

    if response.status_code == 404:
        raise CompoundNotFoundError(f"No compound found for '{name}'.")

    # If the GET request returns a generic HTTPError, this is raised as an error
    response.raise_for_status()

    # If successful, the GET request returns a JSON object (a dictionary-like file format that is easy to parse) containing the data we requested
    props = response.json()["PropertyTable"]["Properties"][0]

    return {
        "CID": props.get("CID", None),
        "IUPAC name": props.get("IUPACName", "N/A"),
        "Molecular formula": props.get("MolecularFormula", "N/A"),
        "Molecular weight": props.get("MolecularWeight", None),
        "SMILES": props.get("ConnectivitySMILES", "N/A"),
        "H-bond donors": props.get("HBondDonorCount", None),
        "H-bond acceptors": props.get("HBondAcceptorCount", None),
        "Rotatable bonds": props.get("RotatableBondCount", None),
        "CAS identifier": get_CAS(props["CID"]),
    }


def get_CAS(cid):
    '''This function accesses the PubChem PUG REST API to retrieve the CAS identifier of a chemical.'''

    url = f"{BASE}/compound/cid/{cid}/synonyms/JSON"

    # Given the url variable, we make a GET request to the PubChem API and wait for a response for 10 seconds before timing out
    response = requests.get(url, timeout=10)

    # If the GET request returns a generic HTTPError, this is raised as an error
    response.raise_for_status()

    # If successful, the GET request returns a JSON object (a dictionary-like file format that is easy to parse) containing the data we requested
    synonyms = response.json()["InformationList"]["Information"][0]["Synonym"]

    pattern = re.compile(r"^\d{2,7}-\d{2}-\d$")

    for synonym in synonyms:
        if pattern.match(synonym):
            return synonym
    return None