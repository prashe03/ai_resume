"""Canonical skill taxonomy, alias mapping, categorization, and learning metadata."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable

from app.models.schemas import CategorizedSkills


@dataclass(frozen=True)
class SkillDefinition:
    canonical: str
    category: str  # languages | frameworks | cloud_devops | databases | ai_data | tools | soft_skills
    aliases: tuple[str, ...]
    weeks: int = 3
    topics: tuple[str, ...] = ()
    project_idea: str = ""


# Comprehensive canonical skill registry covering software, data, AI/ML, cloud, and product skills.
SKILL_REGISTRY: tuple[SkillDefinition, ...] = (
    # Languages
    SkillDefinition("Python", "languages", ("python", "py", "python3"), 3, ("AsyncIO & typing", "Data structures & OOP", "Testing with Pytest"), "Build a REST API CLI & async data pipeline in Python."),
    SkillDefinition("TypeScript", "languages", ("typescript", "ts"), 2, ("Strict types & generics", "Type narrowing & utility types", "React/Node typing"), "Migrate a JavaScript app to strict TypeScript with typed API contracts."),
    SkillDefinition("JavaScript", "languages", ("javascript", "js", "ecmascript", "es6"), 3, ("ES6+ async/await", "DOM & event loop", "Modern module patterns"), "Create an interactive SPA consuming public REST APIs."),
    SkillDefinition("Java", "languages", ("java", "java 17", "java 21", "jdk"), 4, ("Collections & streams", "Concurrency", "Spring Boot basics"), "Implement a microservice with Spring Boot and JUnit tests."),
    SkillDefinition("Go", "languages", ("go", "golang"), 3, ("Goroutines & channels", "Interfaces & error handling", "net/http services"), "Build a concurrent webhook worker service in Go."),
    SkillDefinition("C++", "languages", ("c++", "cpp"), 5, ("Modern C++17/20", "Memory management & smart pointers", "STL algorithms"), "Implement a high-throughput in-memory cache or parser in C++."),
    SkillDefinition("C#", "languages", ("c#", "csharp", ".net", "dotnet"), 4, ("LINQ & async/await", "ASP.NET Core Web API", "Entity Framework"), "Build a clean-architecture REST API using ASP.NET Core."),
    SkillDefinition("Rust", "languages", ("rust", "rustlang"), 5, ("Ownership & borrowing", "Traits & generics", "Tokio async"), "Create a fast CLI file analyzer or HTTP server in Rust."),
    SkillDefinition("SQL", "languages", ("sql", "t-sql", "pl/sql", "plsql"), 2, ("Joins, CTEs & window functions", "Indexing & query plans", "Schema normalization"), "Design an analytics database schema with complex reporting queries."),
    SkillDefinition("Bash", "languages", ("bash", "shell", "shell scripting", "zsh"), 1, ("Pipelines & text tools", "Automation scripts", "Process management"), "Write automated deployment and log-rotation shell scripts."),

    # Frameworks & Libraries
    SkillDefinition("React", "frameworks", ("react", "react.js", "reactjs"), 3, ("Hooks & state patterns", "Performance & memoization", "Testing Library"), "Build a responsive analytics dashboard with reusable React hooks."),
    SkillDefinition("Next.js", "frameworks", ("next.js", "nextjs", "next"), 2, ("App Router & Server Components", "SSR/SSG & caching", "API routes"), "Build an SEO-friendly full-stack web app with Next.js App Router."),
    SkillDefinition("Node.js", "frameworks", ("node.js", "nodejs", "node"), 2, ("Event loop & streams", "REST APIs & middleware", "Auth & validation"), "Create a scalable backend API with rate limiting and JWT auth."),
    SkillDefinition("Express.js", "frameworks", ("express", "express.js", "expressjs"), 1, ("Routing & middleware", "Error handling", "OpenAPI docs"), "Build a modular Express REST service with validation middleware."),
    SkillDefinition("FastAPI", "frameworks", ("fastapi", "fast api"), 2, ("Pydantic validation", "Dependency injection", "Async endpoints & OpenAPI"), "Build an ML inference or document-processing API with FastAPI."),
    SkillDefinition("Django", "frameworks", ("django", "django rest framework", "drf"), 3, ("ORM & migrations", "DRF serializers & viewsets", "Auth & admin"), "Build a multi-tenant SaaS backend with Django REST Framework."),
    SkillDefinition("Flask", "frameworks", ("flask",), 1, ("Blueprints & routing", "SQLAlchemy integration", "REST patterns"), "Build a lightweight microservice with Flask and Pytest."),
    SkillDefinition("Spring Boot", "frameworks", ("spring boot", "spring", "springboot"), 4, ("Spring Web & DI", "Spring Data JPA", "Spring Security"), "Build a production-ready CRUD & auth service with Spring Boot."),
    SkillDefinition("Angular", "frameworks", ("angular", "angularjs"), 3, ("Components & RxJS", "Dependency injection", "NgRx state"), "Create an enterprise admin portal using Angular and RxJS."),
    SkillDefinition("Vue.js", "frameworks", ("vue", "vue.js", "vuejs", "nuxt"), 2, ("Composition API", "Pinia state management", "Vue Router"), "Build a real-time task board with Vue 3 Composition API."),
    SkillDefinition("Tailwind CSS", "frameworks", ("tailwind", "tailwind css", "tailwindcss"), 1, ("Utility-first layout", "Design tokens & dark mode", "Responsive grids"), "Design a polished component library using Tailwind CSS."),
    SkillDefinition("GraphQL", "frameworks", ("graphql", "apollo", "gql"), 2, ("Schemas & resolvers", "N+1 & DataLoader", "Client caching"), "Expose a typed GraphQL API over an existing relational database."),
    SkillDefinition("REST APIs", "frameworks", ("rest", "rest api", "rest apis", "restful", "restful apis"), 2, ("Resource modeling & status codes", "Pagination & versioning", "OpenAPI / Swagger"), "Design and document a versioned REST API with OpenAPI specs."),

    # Cloud & DevOps
    SkillDefinition("AWS", "cloud_devops", ("aws", "amazon web services", "ec2", "s3", "aws lambda", "ecs", "eks"), 4, ("IAM, VPC & S3", "Compute (EC2/ECS/Lambda)", "CloudWatch & IaC"), "Deploy a containerized full-stack app to AWS ECS/Lambda with S3 storage."),
    SkillDefinition("Google Cloud", "cloud_devops", ("gcp", "google cloud", "google cloud platform", "cloud run", "bigquery"), 4, ("Cloud Run & IAM", "Cloud Storage & Pub/Sub", "Vertex AI / BigQuery"), "Deploy an API service to Cloud Run backed by Cloud SQL and Storage."),
    SkillDefinition("Azure", "cloud_devops", ("azure", "microsoft azure", "aks"), 4, ("Azure App Service & Functions", "Entra ID & Key Vault", "Azure DevOps"), "Deploy a containerized microservice to Azure Container Apps."),
    SkillDefinition("Docker", "cloud_devops", ("docker", "dockerfile", "docker compose", "containers"), 2, ("Multi-stage Dockerfiles", "Docker Compose", "Image security & optimization"), "Containerize a multi-service frontend, backend, and database stack."),
    SkillDefinition("Kubernetes", "cloud_devops", ("kubernetes", "k8s", "helm"), 4, ("Pods, Deployments & Services", "Ingress, ConfigMaps & Secrets", "Helm charts & autoscaling"), "Deploy a resilient microservice with health probes and HPA on Kubernetes."),
    SkillDefinition("Terraform", "cloud_devops", ("terraform", "iac", "infrastructure as code"), 3, ("Providers, state & modules", "Plan/apply workflows", "Remote state locking"), "Provision cloud networking, storage, and compute cleanly via Terraform."),
    SkillDefinition("CI/CD", "cloud_devops", ("ci/cd", "cicd", "github actions", "gitlab ci", "jenkins", "circleci"), 2, ("Automated test & lint gates", "Build & container publishing", "Zero-downtime deploys"), "Set up a GitHub Actions pipeline with tests, security scans, and deployment."),
    SkillDefinition("Linux", "cloud_devops", ("linux", "ubuntu", "unix"), 2, ("Permissions & systemd", "Networking & debugging", "Performance profiling"), "Automate server provisioning and service monitoring on Linux."),

    # Databases
    SkillDefinition("PostgreSQL", "databases", ("postgresql", "postgres", "psql"), 2, ("Indexing & EXPLAIN ANALYZE", "JSONB & CTEs", "Transactions & locking"), "Optimize slow queries and implement full-text search in PostgreSQL."),
    SkillDefinition("MySQL", "databases", ("mysql", "mariadb"), 2, ("InnoDB indexing", "Query tuning", "Backup & replication"), "Model an e-commerce schema with optimized indexes in MySQL."),
    SkillDefinition("MongoDB", "databases", ("mongodb", "mongo", "nosql"), 2, ("Document schema design", "Aggregation pipelines", "Compound indexing"), "Build a catalog service using MongoDB aggregation pipelines."),
    SkillDefinition("Redis", "databases", ("redis", "elasticache"), 2, ("Caching strategies", "Rate limiting & sessions", "Pub/Sub & streams"), "Add Redis caching and sliding-window rate limiting to an API."),
    SkillDefinition("Elasticsearch", "databases", ("elasticsearch", "opensearch", "elastic"), 3, ("Inverted indexes & analyzers", "Full-text & vector search", "Aggregations"), "Build a faceted search engine with Elasticsearch."),

    # AI / ML / Data
    SkillDefinition("Machine Learning", "ai_data", ("machine learning", "ml", "supervised learning", "scikit-learn", "sklearn"), 4, ("Feature engineering & validation", "Model selection & tuning", "Evaluation metrics"), "Train, evaluate, and serve a classification/regression pipeline with scikit-learn."),
    SkillDefinition("Deep Learning", "ai_data", ("deep learning", "neural networks", "pytorch", "tensorflow", "keras"), 5, ("Neural architectures", "Training loops & regularization", "Transfer learning"), "Fine-tune a pretrained neural model and export it for inference."),
    SkillDefinition("NLP", "ai_data", ("nlp", "natural language processing", "spacy", "hugging face", "huggingface", "transformers"), 4, ("Tokenization & embeddings", "Text classification & NER", "Semantic search"), "Build a document entity extractor and semantic search pipeline."),
    SkillDefinition("LLMs & Generative AI", "ai_data", ("llm", "llms", "generative ai", "genai", "openai", "gemini", "langchain", "llamaindex", "rag", "prompt engineering"), 3, ("Structured output & tool calling", "RAG & vector indexing", "Evals & guardrails"), "Build a RAG Q&A assistant with citation tracking and automated evals."),
    SkillDefinition("Vector Databases", "ai_data", ("vector database", "vector databases", "pinecone", "weaviate", "chromadb", "qdrant", "pgvector", "faiss"), 2, ("Chunking & embeddings", "Hybrid search (BM25 + dense)", "Metadata filtering"), "Index technical docs in pgvector/Qdrant and benchmark retrieval accuracy."),
    SkillDefinition("Pandas & NumPy", "ai_data", ("pandas", "numpy", "data wrangling"), 2, ("Vectorized transforms", "Grouping, merging & cleaning", "Memory optimization"), "Create an automated ETL cleaning and exploratory analysis notebook."),
    SkillDefinition("Apache Spark", "ai_data", ("spark", "pyspark", "apache spark"), 4, ("DataFrames & Catalyst", "Partitioning & skew handling", "ETL pipelines"), "Process multi-gigabyte datasets into Parquet tables using PySpark."),
    SkillDefinition("Data Visualization", "ai_data", ("tableau", "power bi", "powerbi", "matplotlib", "seaborn", "plotly", "data visualization"), 2, ("Executive KPI dashboards", "Storytelling with charts", "Interactive filtering"), "Build an interactive KPI dashboard with drill-down views."),

    # Tools & Engineering Practices
    SkillDefinition("Git", "tools", ("git", "github", "gitlab", "bitbucket"), 1, ("Branching & rebasing", "PR code reviews", "Conflict resolution"), "Maintain a clean Git workflow with conventional commits and PR checks."),
    SkillDefinition("System Design", "tools", ("system design", "distributed systems", "microservices", "architecture"), 4, ("Caching, queues & sharding", "Consistency & availability", "API & capacity estimation"), "Author an architecture design doc for a scalable distributed service."),
    SkillDefinition("Testing & QA", "tools", ("pytest", "jest", "vitest", "playwright", "cypress", "unit testing", "tdd", "automated testing"), 2, ("Unit & integration tests", "Mocking & fixtures", "E2E browser tests"), "Achieve 85%+ meaningful test coverage across API and UI flows."),
    SkillDefinition("Agile / Scrum", "tools", ("agile", "scrum", "kanban", "jira"), 1, ("Sprint planning & estimation", "Backlog refinement", "Retrospectives"), "Lead sprint planning and track delivery metrics for a team project."),

    # Soft Skills
    SkillDefinition("Leadership", "soft_skills", ("leadership", "mentoring", "tech lead", "team lead"), 2, ("Technical mentorship", "Architecture reviews", "Decision alignment"), "Mentor a junior developer or lead a cross-team RFC."),
    SkillDefinition("Communication", "soft_skills", ("communication", "stakeholder management", "cross-functional", "presentation"), 2, ("Written RFCs & clarity", "Stakeholder updates", "Technical storytelling"), "Write clear technical proposals tailored to engineering and product peers."),
    SkillDefinition("Problem Solving", "soft_skills", ("problem solving", "analytical", "troubleshooting", "debugging"), 2, ("Root-cause analysis", "Trade-off evaluation", "Systematic debugging"), "Document postmortems and root-cause analyses for production issues."),
)

_ALIAS_TO_DEF: dict[str, SkillDefinition] = {}
_CANONICAL_TO_DEF: dict[str, SkillDefinition] = {}

for _defn in SKILL_REGISTRY:
    _CANONICAL_TO_DEF[_defn.canonical.lower()] = _defn
    _ALIAS_TO_DEF[_defn.canonical.lower()] = _defn
    for _alias in _defn.aliases:
        _ALIAS_TO_DEF[_alias.lower()] = _defn


def normalize_skill(raw_skill: str) -> str:
    """Map an arbitrary skill string or alias to its canonical skill name."""
    cleaned = raw_skill.strip()
    if not cleaned:
        return ""
    lowered = cleaned.lower()
    if lowered in _ALIAS_TO_DEF:
        return _ALIAS_TO_DEF[lowered].canonical
    # Strip trailing versions or punctuation like 'React 18' or 'Python 3.11'
    stripped = re.sub(r"\s+v?\d+(\.\d+)*$", "", lowered).strip()
    if stripped in _ALIAS_TO_DEF:
        return _ALIAS_TO_DEF[stripped].canonical
    return cleaned


def extract_skills_from_text(text: str) -> list[str]:
    """Find canonical skills mentioned in free-form resume or job description text."""
    if not text:
        return []
    lowered = text.lower()
    found: list[str] = []
    seen: set[str] = set()

    for defn in SKILL_REGISTRY:
        candidates = (defn.canonical.lower(), *defn.aliases)
        for alias in candidates:
            if _contains_token(lowered, alias):
                if defn.canonical not in seen:
                    seen.add(defn.canonical)
                    found.append(defn.canonical)
                break
    return found


def _contains_token(text_lower: str, term: str) -> bool:
    """Match a skill alias on token boundaries (handling symbols like C++, C#, .NET, Node.js)."""
    escaped = re.escape(term)
    pattern = rf"(?<![a-z0-9]){escaped}(?![a-z0-9])"
    return re.search(pattern, text_lower) is not None


def deduplicate_skills(skills: Iterable[str]) -> list[str]:
    """Normalize and deduplicate skills while preserving order."""
    result: list[str] = []
    seen: set[str] = set()
    for raw in skills:
        canonical = normalize_skill(raw)
        if not canonical:
            continue
        key = canonical.lower()
        if key not in seen:
            seen.add(key)
            result.append(canonical)
    return result


def categorize_skills(skills: Iterable[str]) -> CategorizedSkills:
    """Group skills into structured categories for dashboard inspection."""
    buckets: dict[str, list[str]] = {
        "languages": [],
        "frameworks": [],
        "cloud_devops": [],
        "databases": [],
        "ai_data": [],
        "tools": [],
        "soft_skills": [],
    }
    for skill in deduplicate_skills(skills):
        defn = _ALIAS_TO_DEF.get(skill.lower()) or _CANONICAL_TO_DEF.get(skill.lower())
        category = defn.category if defn else "tools"
        buckets[category].append(skill)
    return CategorizedSkills(**buckets)


def get_skill_definition(skill_name: str) -> SkillDefinition | None:
    """Return registry metadata for a canonical skill or alias."""
    key = normalize_skill(skill_name).lower()
    return _CANONICAL_TO_DEF.get(key) or _ALIAS_TO_DEF.get(key)
