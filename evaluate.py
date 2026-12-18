from model import actionable
import re

# Separate hand-written wording. Small diagnostic set, not production accuracy.
examples = [
    (True,'Please submit your DBMS assignment 2 before 23 December 2026'),
    (True,'Operating Systems internal 2 on 28/12/2026 at 10 AM'),
    (True,'CN lab record must reach me by 22/12/2026'),
    (True,'Physics quiz takes place 21/12/2026'),
    (True,'Deadline for DSA project: 20/12/2026'),
    (False,'DBMS quiz results available 23 December 2026'),
    (False,'CN assignment 2 was cancelled 28/12/2026'),
    (False,'OS internal 2 scores published on 22/12/2026'),
    (False,'Physics quiz solutions for 21/12/2026'),
    (False,'DSA project completed on 20/12/2026'),
]
for name, predict in [('rules',lambda s: bool(re.search(r"\b(submit|due|deadline|by|scheduled)\b",s,re.I))),
                      ('naive Bayes',actionable)]:
    errors = [text for expected,text in examples if predict(text)!=expected]
    print(name,len(examples)-len(errors),'/',len(examples), 'misses:',errors)
