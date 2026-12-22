"""Explainable resume matching for English technical resumes."""
import re
from sklearn.feature_extraction.text import TfidfVectorizer

roles = {
'Backend Developer':'Python|SQL|REST APIs|Git|FastAPI|PostgreSQL|Docker|Testing|Linux|Redis',
'Frontend Developer':'HTML|CSS|JavaScript|React|Git|REST APIs|TypeScript|Testing|Accessibility',
'Data Analyst':'SQL|Python|Excel|Power BI|Pandas|Statistics|Tableau|Data cleaning',
'Full Stack Developer':'HTML|CSS|JavaScript|React|Python|SQL|Git|REST APIs|Docker|Testing',
'ML Engineer':'Python|Pandas|NumPy|scikit-learn|Machine learning|Statistics|Git|Docker|PyTorch',
'Cloud Engineer':'AWS|Linux|Docker|Kubernetes|Git|Python|Terraform|CI/CD|Networking'}
extra='Java|C++|C#|Node.js|Express|Django|Flask|MySQL|MongoDB|SQLite|Angular|Vue|PHP|Laravel|Spring Boot|Go|Rust|Kotlin|Swift|Flutter|Azure|GCP|TensorFlow|NLP|Figma|Tailwind|GraphQL|Firebase|Communication|Agile|Jira|Selenium|Spark|ETL|R|Next.js|Bootstrap|PowerPoint|DBMS|OOP|DSA|Bash|.NET|Jenkins|GitHub Actions|Oracle|Salesforce|React Native|Android|iOS|Jupyter|Hadoop|Matplotlib|Seaborn|Excel VBA'
catalog=sorted(set('|'.join([*roles.values(),extra]).split('|')))
aliases={'REST APIs':'rest|restful|rest api|restful apis?', 'Git':'github|gitlab','PostgreSQL':'postgres','Testing':'pytest|jest|unit tests?|unit testing|junit','JavaScript':'js|es6','React':r'react\.?js','Node.js':r'nodejs|node js','Machine learning':'ml','Power BI':'powerbi','scikit-learn':'sklearn','HTML':'html5','CSS':'css3','OOP':'object oriented programming','AWS':'amazon web services','NumPy':'numpy','Go':'golang','Excel':'ms excel'}
patterns={s:re.compile(r'(?<![\w])(?:'+re.escape(s)+'|'+aliases.get(s,re.escape(s))+r')(?![\w])',0 if s in ['R','Go'] else re.I) for s in catalog}
def detect(t):
    return [k for k,v in patterns.items() if v.search(t)]

def analyze(cv,jd,role):
    lines=[l.strip() for l in cv.splitlines() if l.strip()]
    if len(cv.split())<8: raise ValueError('Add more resume text, including your skills and projects.')
    known=detect(cv)
    def compare(name,skills):
        hits=[s for s in skills if s in known]
        return dict(name=name,score=round(100*len(hits)/len(skills)),hits=hits,missing=[s for s in skills if s not in hits])
    ranking=sorted([compare(n,v.split('|')) for n,v in roles.items()],key=lambda r:-r['score'])
    if role=='Custom job':
        target=detect(jd)
        if not target: raise ValueError('No supported job skills found. Try a more detailed job description or select a preset.')
        result=compare(role,target)
    else:
        target=roles[role].split('|')
        result=compare(role,target)
        jd=' '.join(target)
    # Rank relevant excerpts using cosine similarity on normalized TF-IDF vectors.
    snippets=[s[:350] for line in lines for s in re.split(r'(?<=[.!?])\s+',line) if len(s)>8][:600]
    excerpts=[]
    if snippets:
        matrix=TfidfVectorizer(stop_words='english',token_pattern=r'(?u)\b\w[\w+#.]*\b|c\+\+').fit_transform([jd,*snippets])
        sim=(matrix[1:]@matrix[0].T).toarray().ravel()
        excerpts=[snippets[i] for i in sim.argsort()[::-1] if sim[i]>0][:3]
    evidence={s:next(l[max(0,m.start()-85):m.end()+135] for l in lines if (m:=patterns[s].search(l))) for s in result['hits']}
    checks={'Email address':r'[\w.+-]+@[\w.-]+\.\w+', 'Project section':r'\bprojects?\b','Education details':r'\b(education|bca|bachelor|university|degree)\b','Portfolio link':r'github\.com/|linkedin\.com/|https?://','Measurable impact':r'\d+\s*(%|users|records|requests|students|events|ms\b|hours|tests|seconds)'}
    return dict(current=result,ranking=ranking,evidence=evidence,excerpts=excerpts,checks={k:bool(re.search(v,cv,re.I)) for k,v in checks.items()},words=len(cv.split()))
