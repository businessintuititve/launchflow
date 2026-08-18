from src.medical_evidence.pubmed import PubMedClient
from src.medical_evidence.pmc import PMCClient
from src.medical_evidence.pubchem import PubChemClient


def main():
    pubmed = PubMedClient()
    pmids = pubmed.search("lisdexamfetamine AND fluoxetine", retmax=3)
    print("PubMed PMIDs:", pmids)

    if pmids:
        records = pubmed.fetch(pmids)
        print("First title:", records[0]["title"])
        print("PMC conversion:", PMCClient().convert_ids([pmids[0]]))

    print("Fluoxetine:", PubChemClient().resolve_name("fluoxetine"))


if __name__ == "__main__":
    main()
