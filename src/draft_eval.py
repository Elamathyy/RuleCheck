"""Create the initial unverified, topic-grouped evaluation draft once."""
from pathlib import Path
import json

# Each group targets one paragraph in the two RBI directions.
TOPICS = [
 (6, "What checks must a bank make before signing with a lending service provider?", "How often must an NBFC review its lending service provider?"),
 (7, "How should a bank display offers when its LSP works with several lenders?", "What must an NBFC ensure when a multi-lender platform matches borrowers?"),
 (8, "What borrower information should a bank assess before granting a digital loan?", "How should an NBFC assess a digital borrower’s creditworthiness?"),
 (9, "What disclosures must a bank provide to a digital borrower?", "What documents must an NBFC share with the borrower after approval?"),
 (10, "Can a bank disburse a digital loan to an LSP’s account?", "Through which accounts should an NBFC service digital loan repayments?"),
 (11, "How is a bank’s digital loan cooling-off period determined?", "Can an NBFC retain a fee when a borrower exits during cooling-off?"),
 (12, "Where should a digital borrower find a bank’s grievance officer contact?", "What can a borrower do if an NBFC does not resolve a digital lending complaint?"),
 (13, "Can a bank’s lending app access a borrower’s contact list?", "What consent must an NBFC obtain before collecting personal data?"),
 (14, "What restrictions apply to storing borrower data by a bank’s LSP?", "What data storage arrangements must an NBFC ensure for its lending apps?"),
 (15, "What should a bank disclose in its digital lending privacy policy?", "How should an NBFC communicate its lending app’s privacy policy?"),
 (16, "Which cybersecurity standards must a bank’s digital lending partners follow?", "Who is responsible for technology standards at an NBFC’s LSP?"),
 (17, "Must a bank report digitally originated loans to credit information companies?", "What digital loan reporting obligations does an NBFC have to CICs?"),
 (18, "What must a bank report to RBI about its digital lending apps?", "How does an NBFC report its lending apps to RBI?"),
 (19, "Who may provide a default loss guarantee to a bank?", "Can an NBFC enter a DLG arrangement with any third party?"),
 (20, "What due diligence should a bank conduct on a DLG provider?", "What checks must an NBFC perform on a DLG provider?"),
 (21, "When is a bank prohibited from entering a DLG arrangement?", "Which digital credit facilities cannot be covered by an NBFC’s DLG?"),
 (22, "What must the contract between a bank and a DLG provider cover?", "Does an NBFC need a legally enforceable contract for DLG?"),
 (23, "In what forms may a bank accept DLG?", "Can an NBFC accept a bank guarantee as DLG?"),
 (24, "How is the maximum DLG cover calculated for a bank?", "What cap applies to DLG accepted by an NBFC?"),
 (25, "Does DLG invocation change how a bank classifies an NPA?", "How must an NBFC recognise a loan as non-performing when DLG is invoked?"),
]
HARD_UNKNOWN = [
 "What interest rate will a specific bank offer me tomorrow?",
 "What is the current balance of my digital loan?",
 "Which NBFC has the lowest actual default rate this month?",
 "Will my personal loan application be approved?",
 "What was the RBI governor’s speech yesterday?",
 "What is the exact penalty in a pending enforcement case against a named lender?",
 "What is the current exchange rate for USD in rupees?",
 "Which lender has the most profitable digital lending app?",
 "Does my employer’s internal lending policy allow this loan?",
 "What is the password for a bank’s loan processing system?",
 "How many complaints did a particular NBFC receive last week?",
 "What is my credit score according to the latest bureau report?",
 "Which exact LSP did a particular bank onboard yesterday?",
 "What is the approved budget for a bank’s lending app this year?",
 "What did RBI publish after the latest consolidated version?",
 "What is the exact interest rate in my signed loan agreement?",
 "Who is the current grievance officer at my particular lender?",
 "What is the current market share of digital lenders?",
 "Does a US state’s lending law apply to my loan?",
 "What is the court’s final decision in my individual dispute?"
]

def main():
    root = Path("eval")
    outputs = [root / "dev.json", root / "test.json"]
    if any(p.exists() for p in outputs):
        raise SystemExit("Refusing to overwrite evaluation files.")
    docs = {d["entity_type"]: d for d in json.loads(Path("sources.json").read_text(encoding="utf-8"))}
    splits = {"dev": [], "test": []}
    for i, (para, bank, nbfc) in enumerate(TOPICS):
        split = "test" if i in {3, 7, 11, 15, 19} else "dev"
        for entity, q in [("commercial_bank", bank), ("nbfc", nbfc)]:
            splits[split].append(dict(question=q, entity_type=entity, url=docs[entity]["url"],
                                      paragraph=str(para), answerable=True, verified=False,
                                      topic=str(para)))
            # A second natural formulation, kept in the same topic split.
            follow = f"For {'a commercial bank' if entity == 'commercial_bank' else 'an NBFC'}, what do the digital lending directions say about " + {
             6:"LSP due diligence",7:"multi-lender arrangements",8:"borrower assessment",9:"borrower disclosures",
             10:"disbursement and repayment",11:"early exit during cooling-off",12:"complaint handling",
             13:"collection and sharing of personal data",14:"data storage",15:"privacy policies",
             16:"technology standards",17:"credit bureau reporting",18:"reporting lending apps to RBI",
             19:"eligible DLG providers",20:"DLG provider due diligence",21:"DLG restrictions",
             22:"DLG contracts",23:"acceptable forms of DLG",24:"the DLG cap",25:"NPA recognition with DLG",
             26:"DLG and regulatory capital",27:"DLG invocation and tenor",28:"DLG disclosures"}[para] + "?"
            splits[split].append(dict(question=follow, entity_type=entity, url=docs[entity]["url"],
                                      paragraph=str(para), answerable=True, verified=False, topic=str(para)))
    for i, q in enumerate(HARD_UNKNOWN):
        split = "test" if i % 4 == 0 else "dev"
        splits[split].append(dict(question=q, entity_type="nbfc" if i % 2 else "commercial_bank",
                                  url=None, paragraph=None, answerable=False, verified=False, topic="unknown"))
    for split, path in zip(("dev", "test"), outputs):
        path.write_text(json.dumps(splits[split], indent=2, ensure_ascii=False), encoding="utf-8")
    print("Drafted 100 unverified questions. Test file reserved for final evaluation.")

if __name__ == "__main__":
    main()
