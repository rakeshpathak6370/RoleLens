"""Explainable resume matching for English technical resumes."""

import re
from sklearn.feature_extraction.text import TfidfVectorizer

roles = {
    "Backend Developer": "Python|SQL|REST APIs|Git|FastAPI|PostgreSQL|Docker|Testing|Linux|Redis",
    "Frontend Developer": "HTML|CSS|JavaScript|React|Git|REST APIs|TypeScript|Testing|Accessibility",
    "Data Analyst": "SQL|Python|Excel|Power BI|Pandas|Statistics|Tableau|Data cleaning",
    "Full Stack Developer": "HTML|CSS|JavaScript|React|Python|SQL|Git|REST APIs|Docker|Testing",
    "ML Engineer": "Python|Pandas|NumPy|scikit-learn|Machine learning|Statistics|Git|Docker|PyTorch",
    "Cloud Engineer": "AWS|Linux|Docker|Kubernetes|Git|Python|Terraform|CI/CD|Networking",
    "Data Engineer": "Python|SQL|ETL|Spark|Airflow|Data modeling|AWS|Git|Docker",
    "DevOps Engineer": "Linux|Docker|Kubernetes|Terraform|CI/CD|Git|Bash|AWS|Monitoring",
    "QA Engineer": "Testing|Selenium|SQL|REST APIs|Git|CI/CD|Postman|Jira",
    "Android Developer": "Kotlin|Java|Android|Git|REST APIs|Testing|Firebase|SQLite",
    "Business Analyst": "Excel|SQL|Power BI|Tableau|Communication|Agile|Jira|Statistics",
    "Data Scientist": "Python|Pandas|NumPy|SQL|Statistics|Machine learning|scikit-learn|Matplotlib|Jupyter",
}
extra = "Java|C++|C#|Node.js|Express|Django|Flask|MySQL|MongoDB|SQLite|Angular|Vue|PHP|Laravel|Spring Boot|Go|Rust|Kotlin|Swift|Flutter|Azure|GCP|TensorFlow|NLP|Figma|Tailwind|GraphQL|Firebase|Communication|Agile|Jira|Selenium|Spark|ETL|R|Next.js|Bootstrap|PowerPoint|DBMS|OOP|DSA|Bash|.NET|Jenkins|GitHub Actions|Oracle|Salesforce|React Native|Android|iOS|Jupyter|Hadoop|Matplotlib|Seaborn|Excel VBA"
catalog = sorted(set("|".join([*roles.values(), extra]).split("|")))
aliases = {
    "REST APIs": "rest|restful|rest api|restful apis?",
    "Git": "github|gitlab",
    "PostgreSQL": "postgres",
    "Testing": "pytest|jest|unit tests?|unit testing|junit",
    "JavaScript": "js|es6",
    "React": r"react\.?js",
    "Node.js": r"nodejs|node js",
    "Machine learning": "ml",
    "Power BI": "powerbi",
    "scikit-learn": "sklearn",
    "HTML": "html5",
    "CSS": "css3",
    "OOP": "object oriented programming",
    "AWS": "amazon web services",
    "NumPy": "numpy",
    "Go": "[Gg]olang",
    "Excel": "ms excel",
    "CI/CD": r"ci[- /]cd|continuous integration",
    "Kubernetes": "k8s",
    "Data modeling": "data modelling",
}
patterns = {
    s: re.compile(
        r"(?<![\w])(?:"
        + re.escape(s)
        + "|"
        + aliases.get(s, re.escape(s))
        + r")(?![\w])",
        0 if s in ["R", "Go"] else re.I,
    )
    for s in catalog
}

PRACTICE = {
    "Docker": "Containerize a small API. Write a Dockerfile and verify that a teammate can run it with one command.",
    "Linux": "Run your app on Linux. Use logs to diagnose a failed start and document the fix.",
    "Redis": "Cache a frequently used query with a short expiry. Compare response times before and after caching.",
    "SQL": "Join two related tables and summarize monthly activity. Check totals against the raw records.",
    "Python": "Write a CSV cleaning script and test it on missing values and duplicate rows.",
    "Testing": "Add tests for a valid request, a missing field and an invalid input. Record the outcomes.",
    "React": "Build a searchable results list with loading, empty and error states.",
    "TypeScript": "Define types for an API response and handle optional fields without using any.",
    "Power BI": "Build a dashboard with a date filter and verify one metric against the source data.",
    "Git": "Create a feature branch, open a pull request and document how to review the change.",
    "Kubernetes": "Deploy a small service locally and demonstrate a rolling update and rollback.",
    "Excel": "Use a pivot table to compare monthly trends. Validate one total with a formula.",
    "REST APIs": "Build a paginated endpoint with input validation and document a sample request.",
    "Machine learning": "Compare a model with a simple baseline on held-out data and explain two errors.",
    "CI/CD": "Run your project tests on each pull request and show how a failing test blocks a build.",
    "Statistics": "Report the median and spread of a dataset and explain the effect of outliers.",
    "JavaScript": "Build a form with validation and test keyboard navigation and error recovery.",
    "Accessibility": "Navigate your page with the keyboard and correct missing labels or focus indicators.",
    "Pandas": "Merge two CSV files, flag unmatched rows and verify the resulting row count.",
    "PostgreSQL": "Compare a query plan before and after adding an index to a frequently filtered column.",
}


def plan(result, checks):
    tasks = [
        (
            skill,
            PRACTICE.get(
                skill,
                f"Use {skill} in a small project. Record the problem, your approach and a verified outcome.",
            ),
        )
        for skill in result["missing"][:3]
    ]
    if not tasks:
        tasks.append(
            (
                "Show depth",
                "Connect a matched skill to a decision and explain what changed.",
            )
        )
    if not checks["Measurable impact"]:
        tasks.append(
            (
                "Show impact",
                "Add a verified result, such as tests passed, time saved or records processed.",
            )
        )
    if not checks["Portfolio link"]:
        tasks.append(
            (
                "Portfolio",
                "Link a project with setup instructions and a working example.",
            )
        )
    questions = [
        template.format(skill)
        for skill, template in zip(
            result["hits"],
            [
                "Where did you use {} and why did you choose it?",
                "How did you diagnose a problem involving {}?",
                "What alternative to {} did you consider?",
            ],
        )
    ]
    questions.append("Walk through a project and explain one trade-off.")
    return tasks, questions


def detect(t):
    return [k for k, v in patterns.items() if v.search(t)]


def analyze(cv, jd, role):
    lines = [l.strip() for l in cv.splitlines() if l.strip()]
    if len(cv.split()) < 8:
        raise ValueError("Add more resume text, including your skills and projects.")
    known = detect(cv)

    def compare(name, skills):
        hits = [s for s in skills if s in known]
        return dict(
            name=name,
            score=round(100 * len(hits) / len(skills)),
            hits=hits,
            missing=[s for s in skills if s not in hits],
        )

    ranking = sorted(
        [compare(n, v.split("|")) for n, v in roles.items()], key=lambda r: -r["score"]
    )
    if role == "Custom job":
        target = detect(jd)
        if not target:
            raise ValueError(
                "No supported job skills found. Try a more detailed job description or select a preset."
            )
        result = compare(role, target)
    else:
        target = roles[role].split("|")
        result = compare(role, target)
        jd = " ".join(target)
    # Rank relevant excerpts using cosine similarity on normalized TF-IDF vectors.
    snippets = [
        s[:350]
        for line in lines
        for s in re.split(r"(?<=[.!?])\s+", line)
        if len(s) > 8
    ][:600]
    excerpts = []
    if snippets:
        matrix = TfidfVectorizer(
            stop_words="english", token_pattern=r"(?u)\b\w[\w+#.]*\b|c\+\+"
        ).fit_transform([jd, *snippets])
        sim = (matrix[1:] @ matrix[0].T).toarray().ravel()
        excerpts = [snippets[i] for i in sim.argsort()[::-1] if sim[i] > 0][:3]
    # Prefer project evidence over a bare list of keywords.
    lines.sort(
        key=lambda line: (
            bool(
                re.search(
                    r"(?i)\b(built|created|deployed|wrote|designed|developed|tested|implemented|reduced|improved)\b",
                    line,
                )
            ),
            bool(re.search(r"\d", line)),
        ),
        reverse=True,
    )
    evidence = {
        s: next(
            l[max(0, m.start() - 85) : m.end() + 135]
            for l in lines
            if (m := patterns[s].search(l))
        )
        for s in result["hits"]
    }
    checks = {
        "Email address": r"[\w.+-]+@[\w.-]+\.\w+",
        "Project section": r"\bprojects?\b",
        "Education details": r"\b(education|bca|bachelor|university|degree)\b",
        "Portfolio link": r"github\.com/|linkedin\.com/|https?://",
        "Measurable impact": r"\d+\s*(%|users|records|requests|students|events|ms\b|hours|tests|seconds)",
    }
    flags = {key: bool(re.search(pattern, cv, re.I)) for key, pattern in checks.items()}
    tasks, questions = plan(result, flags)
    return dict(
        current=result,
        ranking=ranking,
        evidence=evidence,
        excerpts=excerpts,
        checks=flags,
        words=len(cv.split()),
        tasks=tasks,
        questions=questions,
    )
