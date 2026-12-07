"""Shared test fixtures for resume parser, matcher, and Career Copilot tests."""

from __future__ import annotations

import uuid
from fastapi.testclient import TestClient

TEST_RESUME_TEXT = """Alex Rivera
San Francisco, CA | alex.rivera@example.com | +1 (415) 555-0192
linkedin.com/in/alexrivera | github.com/alexrivera

SUMMARY
Full-Stack Software Engineer with 4+ years of experience building scalable React, TypeScript, and Python web applications, designing REST APIs, and deploying containerized services to cloud environments.

TECHNICAL SKILLS
Languages: Python, TypeScript, JavaScript, SQL, Bash
Frameworks: React, Next.js, FastAPI, Node.js, Tailwind CSS, REST APIs
Databases: PostgreSQL, Redis, MongoDB
Cloud & DevOps: Docker, AWS, CI/CD, Git, Linux
Testing & Practices: Pytest, Jest, Agile

WORK EXPERIENCE
Senior Software Engineer | Nimbus Cloud Apps | Jan 2023 - Present
- Architected a multi-tenant analytics dashboard using React, TypeScript, and Tailwind CSS serving 40,000+ monthly active users.
- Designed high-throughput FastAPI and PostgreSQL microservices, reducing p95 API latency by 42% using Redis caching.
- Built automated GitHub Actions CI/CD pipelines with Docker and Pytest, cutting release time from 2 hours to 12 minutes.

Software Engineer | BrightCart Commerce | Jun 2021 - Dec 2022
- Developed checkout and inventory REST APIs in Node.js and Express.js backed by PostgreSQL and MongoDB.
- Improved frontend Lighthouse performance score from 68 to 95 via code-splitting in React and Next.js.

PROJECTS
PulseMetrics: Open-source real-time API latency monitor built with FastAPI, React, Redis, and Docker.

EDUCATION
B.S. in Computer Science, University of California, Davis | 2021 | GPA: 3.75

CERTIFICATIONS
AWS Certified Developer – Associate
"""

TEST_RESUME_FILENAME = "alex_rivera_fullstack.txt"

TEST_JD_TEXT = """Senior AI Full-Stack Engineer
Company: AetherWorks AI

About the Role:
We are looking for a Senior AI Full-Stack Engineer to build next-generation AI-powered SaaS products with modern React frontends and Python/FastAPI intelligence backends.

Responsibilities:
- Design and ship responsive web dashboards in React, TypeScript, and Tailwind CSS.
- Build reliable FastAPI backend services integrating LLMs & Generative AI, RAG pipelines, and Vector Databases.
- Scale relational data models in PostgreSQL and optimize caching with Redis.
- Containerize and orchestrate production workloads using Docker and Kubernetes on AWS.

Requirements:
- 4+ years of software engineering experience building full-stack web applications.
- Strong proficiency in Python, TypeScript, React, and FastAPI.
- Hands-on experience with LLMs & Generative AI, NLP, and Vector Databases.
- Solid background with PostgreSQL, Docker, AWS, and CI/CD pipelines.
- Bachelor's degree in Computer Science or equivalent practical experience.

Preferred Qualifications:
- Experience with Kubernetes and Terraform for infrastructure automation.
- Familiarity with Redis, GraphQL, and automated testing (Pytest / Playwright).
"""


def create_test_auth_headers(client: TestClient) -> dict[str, str]:
    """Register a unique test user and return Bearer auth headers."""
    email = f"test-{uuid.uuid4().hex[:8]}@example.com"
    resp = client.post(
        "/api/auth/register",
        json={
            "name": "Test User",
            "email": email,
            "password": "password123",
            "role_title": "Software Engineer",
        },
    )
    assert resp.status_code == 200, resp.text
    token = resp.json()["token"]
    return {"Authorization": f"Bearer {token}"}
