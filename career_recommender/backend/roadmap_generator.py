from __future__ import annotations

import re
from typing import Any

from constants.course_ids import (
    BACKEND_API_CERT,
    CLOUD_PRACTITIONER,
    DATA_ANALYTICS_CERT,
    DEPLOYMENT_WORKFLOW,
    DOCKER_FOUNDATIONS,
    EXCEL_FOUNDATIONS,
    FIGMA_FOUNDATIONS,
    FINANCIAL_MODELING_FOUNDATIONS,
    GIT_FOUNDATIONS,
    GOOGLE_ANALYTICS_CERT,
    GOOGLE_ANALYTICS_PREP,
    HUBSPOT_CRM_CERT,
    JAVASCRIPT_FOUNDATIONS,
    LINUX_FOUNDATIONS,
    POSTMAN_API_FOUNDATIONS,
    POWER_BI_CERT,
    PYTHON_FOUNDATIONS,
    REACT_FOUNDATIONS,
    RELIABILITY_ENGINEERING,
    RESPONSIVE_WEB_CERT,
    SEO_FOUNDATIONS,
    SERVICE_ARCHITECTURE,
    SQL_FOUNDATIONS,
    TESTING_GUIDED,
)

COURSE_TITLE_BY_ID = {
    BACKEND_API_CERT: "freeCodeCamp Back End Development and APIs Certification",
    TESTING_GUIDED: "Testing Guided Practice",
    DEPLOYMENT_WORKFLOW: "Deployment Workflow Practice",
    SERVICE_ARCHITECTURE: "Service Architecture Guide",
    RELIABILITY_ENGINEERING: "Reliability Engineering Guide",
    PYTHON_FOUNDATIONS: "Python for Everybody",
    SQL_FOUNDATIONS: "Databases and SQL for Data Science",
    REACT_FOUNDATIONS: "React - The Complete Guide",
    JAVASCRIPT_FOUNDATIONS: "Modern JavaScript Bootcamp",
    RESPONSIVE_WEB_CERT: "Responsive Web Design",
    DOCKER_FOUNDATIONS: "Docker or Cloud Fundamentals",
    CLOUD_PRACTITIONER: "AWS Cloud Practitioner Essentials",
    POSTMAN_API_FOUNDATIONS: "Postman API Fundamentals",
    POWER_BI_CERT: "Microsoft Power BI Data Analyst",
    DATA_ANALYTICS_CERT: "Google Data Analytics Certificate",
    SEO_FOUNDATIONS: "Google SEO Fundamentals",
    EXCEL_FOUNDATIONS: "Excel Skills for Business",
    FINANCIAL_MODELING_FOUNDATIONS: "Financial Modeling for Beginners",
    GIT_FOUNDATIONS: "Version Control with Git",
    LINUX_FOUNDATIONS: "Linux for Beginners",
    FIGMA_FOUNDATIONS: "UI/UX Design with Figma",
    HUBSPOT_CRM_CERT: "HubSpot CRM Certification",
    GOOGLE_ANALYTICS_CERT: "Google Analytics Certification",
    GOOGLE_ANALYTICS_PREP: "Google Analytics Certification Prep",
}

COURSE_ID_BY_SKILL = {
    "python": PYTHON_FOUNDATIONS,
    "sql": SQL_FOUNDATIONS,
    "react": REACT_FOUNDATIONS,
    "fastapi": BACKEND_API_CERT,
    "rest api": BACKEND_API_CERT,
    "api basics": BACKEND_API_CERT,
    "javascript": JAVASCRIPT_FOUNDATIONS,
    "html": RESPONSIVE_WEB_CERT,
    "css": RESPONSIVE_WEB_CERT,
    "seo": SEO_FOUNDATIONS,
    "financial modeling": FINANCIAL_MODELING_FOUNDATIONS,
    "excel": EXCEL_FOUNDATIONS,
    "power bi": POWER_BI_CERT,
    "hubspot": HUBSPOT_CRM_CERT,
    "linux": LINUX_FOUNDATIONS,
    "api testing": POSTMAN_API_FOUNDATIONS,
    "aws": CLOUD_PRACTITIONER,
    "git": GIT_FOUNDATIONS,
    "figma": FIGMA_FOUNDATIONS,
    "google analytics": GOOGLE_ANALYTICS_PREP,
}

LEGACY_TITLE_TO_COURSE_ID = {
    "rest api guided course": BACKEND_API_CERT,
    "fastapi or backend api path": BACKEND_API_CERT,
    "back end development and apis certification (freecodecamp)": BACKEND_API_CERT,
    "fastapi beyond crud": BACKEND_API_CERT,
    "api design patterns": BACKEND_API_CERT,
    "api troubleshooting practice": BACKEND_API_CERT,
    "postman api fundamentals": POSTMAN_API_FOUNDATIONS,
    "postman collections walkthrough": POSTMAN_API_FOUNDATIONS,
    "testing and reliability guides": RELIABILITY_ENGINEERING,
    "frontend testing essentials": TESTING_GUIDED,
    "deployment workflow practice": DEPLOYMENT_WORKFLOW,
    "production app deployment": DEPLOYMENT_WORKFLOW,
    "cloud or docker fundamentals": DOCKER_FOUNDATIONS,
    "cloud practitioner basics": CLOUD_PRACTITIONER,
    "backend case studies": SERVICE_ARCHITECTURE,
    "system design interview practice": SERVICE_ARCHITECTURE,
    "service architecture": SERVICE_ARCHITECTURE,
    "python developer fundamentals": PYTHON_FOUNDATIONS,
    "python application fundamentals": PYTHON_FOUNDATIONS,
    "sql query practice": SQL_FOUNDATIONS,
    "database schema design basics": SQL_FOUNDATIONS,
    "react developer path": REACT_FOUNDATIONS,
    "modern react workflow": REACT_FOUNDATIONS,
    "responsive web design": RESPONSIVE_WEB_CERT,
    "responsive web design fundamentals": RESPONSIVE_WEB_CERT,
    "docker or cloud fundamentals": DOCKER_FOUNDATIONS,
    "excel skills for business": EXCEL_FOUNDATIONS,
    "google data analytics certificate": DATA_ANALYTICS_CERT,
    "microsoft power bi data analyst": POWER_BI_CERT,
    "google seo fundamentals": SEO_FOUNDATIONS,
    "financial modeling for beginners": FINANCIAL_MODELING_FOUNDATIONS,
    "hubspot crm certification": HUBSPOT_CRM_CERT,
    "linux and command-line basics": LINUX_FOUNDATIONS,
    "git workflow practice": GIT_FOUNDATIONS,
    "ui/ux design with figma": FIGMA_FOUNDATIONS,
    "google analytics certification prep": GOOGLE_ANALYTICS_PREP,
    "google analytics certification": GOOGLE_ANALYTICS_CERT,
}


FAMILY_BLUEPRINTS: dict[str, dict[str, Any]] = {
    "product_support": {
        "starter_skills": ["communication", "ticket handling", "crm basics", "sql", "api basics"],
        "total_time": "8-11 months",
        "route_options": [
            {
                "title": "Fastest support route",
                "duration": "6-8 months",
                "description": "Start with customer support operations, then layer CRM ownership and troubleshooting depth quickly.",
                "recommended": False,
            },
            {
                "title": "Balanced technical route",
                "duration": "8-11 months",
                "description": "Blend customer-facing experience with SQL, logs, Linux, and API debugging so you are credible in both support and product conversations.",
                "recommended": True,
            },
            {
                "title": "Portfolio-first route",
                "duration": "9-12 months",
                "description": "Use mock ticket queues, CRM workflows, and troubleshooting playbooks to prove readiness before applying.",
                "recommended": False,
            },
        ],
        "steps": [
            {
                "title": "Customer Support Executive",
                "time_estimate": "1-2 months",
                "timeline": "Month 1-2",
                "objective": "Learn structured customer communication, ticket hygiene, and service-level ownership.",
                "technical_skills": ["communication", "ticket handling", "email support", "chat support"],
                "soft_skills": ["empathy", "active listening", "time management"],
                "tools": ["Zendesk", "Freshdesk", "Google Workspace"],
                "learning_resources": ["Customer support fundamentals", "Support ticket workflow practice"],
                "certifications": ["Zendesk support basics"],
                "projects": ["Create sample customer query handling templates", "Build an FAQ and escalation matrix"],
                "salary_india": "INR 2.4-4.0 LPA",
            },
            {
                "title": "CRM Specialist",
                "time_estimate": "2-3 months",
                "timeline": "Month 3-5",
                "objective": "Own CRM records, lifecycle stages, and support-to-sales handoffs with clean documentation.",
                "technical_skills": ["crm concepts", "excel", "customer lifecycle", "data hygiene"],
                "soft_skills": ["documentation", "stakeholder communication", "follow-through"],
                "tools": ["Salesforce", "HubSpot", "Excel"],
                "learning_resources": ["CRM workflow fundamentals", "Spreadsheet cleanup and reporting drills"],
                "certifications": ["HubSpot CRM Certification"],
                "projects": ["Build a sample CRM workflow in HubSpot free version", "Create a customer status dashboard in Excel"],
                "salary_india": "INR 3.0-5.0 LPA",
            },
            {
                "title": "Technical Support Associate",
                "time_estimate": "2-3 months",
                "timeline": "Month 6-8",
                "objective": "Move from process support into issue triage, environment checks, and technical troubleshooting.",
                "technical_skills": ["networking basics", "linux", "sql", "troubleshooting"],
                "soft_skills": ["problem solving", "calm escalation", "root-cause thinking"],
                "tools": ["Linux", "MySQL", "Postman"],
                "learning_resources": ["Linux and command-line basics", "SQL query practice", "Postman collections walkthrough"],
                "certifications": ["Google IT Support fundamentals"],
                "projects": ["Create a troubleshooting guide for common system issues", "Write SQL queries for support reporting"],
                "salary_india": "INR 4.0-6.5 LPA",
            },
        ],
        "target_template": {
            "time_estimate": "2-3 months",
            "timeline": "Month 9-11",
            "objective": "Be ready to diagnose product issues, analyze logs, and work with engineering on reproducible bugs.",
            "technical_skills": ["debugging", "log analysis", "api basics", "sql", "incident triage"],
            "soft_skills": ["customer handling", "cross-team communication", "prioritization"],
            "tools": ["Postman", "Grafana", "Jira", "SQL client"],
            "learning_resources": ["API troubleshooting practice", "Production incident review exercises"],
            "certifications": ["Postman API fundamentals"],
            "projects": ["Build a product issue triage playbook", "Create an API error reproduction and log-analysis notebook"],
            "salary_india": "INR 5.5-9.0 LPA",
        },
    },
    "data": {
        "starter_skills": ["excel", "sql", "python", "statistics", "data visualization"],
        "total_time": "7-10 months",
        "route_options": [
            {
                "title": "Analytics-first route",
                "duration": "6-8 months",
                "description": "Start with reporting and dashboards, then deepen into SQL, Python, and stakeholder storytelling.",
                "recommended": True,
            },
            {
                "title": "Portfolio-heavy route",
                "duration": "8-10 months",
                "description": "Use public datasets and case studies to prove business problem solving before applying widely.",
                "recommended": False,
            },
        ],
        "steps": [
            {
                "title": "Reporting Analyst Intern",
                "time_estimate": "1-2 months",
                "timeline": "Month 1-2",
                "objective": "Build confidence with spreadsheets, basic cleaning, and recurring business reports.",
                "technical_skills": ["excel", "data cleaning", "basic formulas", "reporting"],
                "soft_skills": ["attention to detail", "communication", "consistency"],
                "tools": ["Excel", "Google Sheets"],
                "learning_resources": ["Spreadsheet analysis fundamentals", "Intro reporting exercises"],
                "certifications": ["Excel Skills for Business"],
                "projects": ["Create a weekly business KPI tracker", "Clean and summarize a public CSV dataset"],
                "salary_india": "INR 2.5-4.5 LPA",
            },
            {
                "title": "Junior Data Analyst",
                "time_estimate": "2-3 months",
                "timeline": "Month 3-5",
                "objective": "Move from spreadsheet reporting into SQL-based analysis and metric storytelling.",
                "technical_skills": ["sql", "joins", "aggregations", "dashboarding"],
                "soft_skills": ["business thinking", "clarity", "question framing"],
                "tools": ["SQL", "Tableau", "Power BI"],
                "learning_resources": ["SQL query practice", "Dashboard design patterns"],
                "certifications": ["Microsoft Power BI Data Analyst"],
                "projects": ["Build a sales or retention dashboard", "Write SQL queries for cohort analysis"],
                "salary_india": "INR 4.0-6.5 LPA",
            },
            {
                "title": "Analytics Associate",
                "time_estimate": "2 months",
                "timeline": "Month 6-7",
                "objective": "Handle cleaner datasets, build repeatable analyses, and explain insights with business impact.",
                "technical_skills": ["python", "pandas", "data visualization", "analytics storytelling"],
                "soft_skills": ["presentation", "ownership", "stakeholder alignment"],
                "tools": ["Python", "Pandas", "Jupyter", "Power BI"],
                "learning_resources": ["Python data analysis workflow", "Visualization best practices"],
                "certifications": ["Google Data Analytics Certificate"],
                "projects": ["Analyze a public product or operations dataset end to end", "Publish a notebook and dashboard pair"],
                "salary_india": "INR 5.0-8.0 LPA",
            },
        ],
        "target_template": {
            "time_estimate": "2-3 months",
            "timeline": "Month 8-10",
            "objective": "Show that you can move from raw data to business decisions with clean analysis and strong communication.",
            "technical_skills": ["sql", "python", "dashboarding", "statistics", "business analysis"],
            "soft_skills": ["stakeholder communication", "problem solving", "decision support"],
            "tools": ["SQL", "Python", "Tableau", "Power BI"],
            "learning_resources": ["Case-study based analytics practice", "Interview-focused SQL drills"],
            "certifications": ["Google Data Analytics Certificate"],
            "projects": ["Build a decision-ready analytics case study", "Create a portfolio page with dashboards and business recommendations"],
            "salary_india": "INR 6.0-10.0 LPA",
        },
    },
    "frontend": {
        "starter_skills": ["html", "css", "javascript", "react", "responsive design"],
        "total_time": "7-10 months",
        "route_options": [
            {
                "title": "UI foundation route",
                "duration": "6-8 months",
                "description": "Master HTML, CSS, JavaScript, and component composition before optimizing polish and performance.",
                "recommended": True,
            },
            {
                "title": "Design-heavy route",
                "duration": "8-10 months",
                "description": "Pair frontend engineering with stronger Figma, UX reasoning, and interaction design proof.",
                "recommended": False,
            },
        ],
        "steps": [
            {
                "title": "Web Design Intern",
                "time_estimate": "1-2 months",
                "timeline": "Month 1-2",
                "objective": "Learn page structure, visual hierarchy, and clean responsive layout habits.",
                "technical_skills": ["html", "css", "responsive design", "basic javascript"],
                "soft_skills": ["visual detail", "feedback handling", "consistency"],
                "tools": ["VS Code", "Figma", "Git"],
                "learning_resources": ["Responsive web design fundamentals", "Figma to HTML practice"],
                "certifications": ["Responsive Web Design"],
                "projects": ["Rebuild a landing page from a Figma reference", "Create a responsive multi-section product page"],
                "salary_india": "INR 2.5-4.5 LPA",
            },
            {
                "title": "Junior Frontend Developer",
                "time_estimate": "2-3 months",
                "timeline": "Month 3-5",
                "objective": "Build reusable components, stateful UI flows, and cleaner application structure.",
                "technical_skills": ["javascript", "react", "component design", "api integration"],
                "soft_skills": ["debugging", "collaboration", "ownership"],
                "tools": ["React", "Git", "Vite"],
                "learning_resources": ["Modern React workflow", "Component architecture walkthroughs"],
                "certifications": ["React developer path"],
                "projects": ["Build a reusable dashboard UI", "Consume an API and present filtered search results"],
                "salary_india": "INR 4.5-7.0 LPA",
            },
            {
                "title": "Frontend Engineer",
                "time_estimate": "2 months",
                "timeline": "Month 6-7",
                "objective": "Improve production readiness with routing, forms, validation, and performance-aware UI patterns.",
                "technical_skills": ["state management", "routing", "forms", "performance basics"],
                "soft_skills": ["trade-off thinking", "testing discipline", "clear communication"],
                "tools": ["React", "Tailwind CSS", "Testing Library"],
                "learning_resources": ["Production-ready frontend patterns", "Accessibility and testing guides"],
                "certifications": ["Frontend testing essentials"],
                "projects": ["Ship a multi-page application with auth and forms", "Audit and improve accessibility on a UI project"],
                "salary_india": "INR 6.0-10.0 LPA",
            },
        ],
        "target_template": {
            "time_estimate": "2-3 months",
            "timeline": "Month 8-10",
            "objective": "Demonstrate that you can build polished, fast, and maintainable product interfaces.",
            "technical_skills": ["react", "javascript", "ui architecture", "testing", "performance optimization"],
            "soft_skills": ["product thinking", "collaboration", "ownership"],
            "tools": ["React", "Tailwind CSS", "Figma", "Testing Library"],
            "learning_resources": ["Frontend system design interviews", "Performance optimization case studies"],
            "certifications": ["Advanced React path"],
            "projects": ["Build and deploy a polished product workflow", "Write a technical case study for a UI feature"],
            "salary_india": "INR 7.0-12.0 LPA",
        },
    },
    "full_stack": {
        "starter_skills": ["html", "css", "javascript", "react", "apis", "sql"],
        "total_time": "8-11 months",
        "route_options": [
            {
                "title": "Balanced builder route",
                "duration": "8-10 months",
                "description": "Build frontend confidence and backend fundamentals together so you can ship end-to-end projects.",
                "recommended": True,
            },
            {
                "title": "Backend-leaning route",
                "duration": "9-11 months",
                "description": "Prioritize APIs and data modeling first, then add enough UI depth to present a polished product.",
                "recommended": False,
            },
        ],
        "steps": [
            {
                "title": "Web Development Intern",
                "time_estimate": "1-2 months",
                "timeline": "Month 1-2",
                "objective": "Strengthen page structure, JavaScript basics, and Git workflow with visible project proof.",
                "technical_skills": ["html", "css", "javascript", "git"],
                "soft_skills": ["learning velocity", "consistency", "feedback handling"],
                "tools": ["VS Code", "Git", "Figma"],
                "learning_resources": ["Responsive UI practice", "JavaScript workflow basics"],
                "certifications": ["Responsive Web Design"],
                "projects": ["Build a responsive product landing page", "Create a vanilla JavaScript CRUD interface"],
                "salary_india": "INR 3.0-5.0 LPA",
            },
            {
                "title": "Junior Full Stack Developer",
                "time_estimate": "2-3 months",
                "timeline": "Month 3-5",
                "objective": "Connect UI, API, and database work inside one coherent application workflow.",
                "technical_skills": ["react", "rest api", "sql", "authentication"],
                "soft_skills": ["debugging", "ownership", "collaboration"],
                "tools": ["React", "FastAPI", "PostgreSQL", "Postman"],
                "learning_resources": ["End-to-end CRUD application patterns", "Database-backed frontend projects"],
                "certifications": ["Full-stack web development path"],
                "projects": ["Build an auth-enabled full-stack app", "Document API and UI flows together"],
                "salary_india": "INR 5.0-8.0 LPA",
            },
            {
                "title": "Full Stack Engineer",
                "time_estimate": "2-3 months",
                "timeline": "Month 6-8",
                "objective": "Improve reliability, testing, and deployment while balancing product UX and backend design.",
                "technical_skills": ["react", "api design", "testing", "deployment"],
                "soft_skills": ["trade-off thinking", "communication", "ownership"],
                "tools": ["React", "FastAPI", "Docker", "Render"],
                "learning_resources": ["Production app deployment", "Testing and architecture guides"],
                "certifications": ["Cloud or Docker fundamentals"],
                "projects": ["Deploy a production-style full-stack app", "Write a short architecture case study"],
                "salary_india": "INR 7.0-11.0 LPA",
            },
        ],
        "target_template": {
            "time_estimate": "2-3 months",
            "timeline": "Month 9-11",
            "objective": "Show that you can ship and explain a polished product from UI to backend and deployment.",
            "technical_skills": ["react", "apis", "sql", "testing", "deployment"],
            "soft_skills": ["product thinking", "ownership", "collaboration"],
            "tools": ["React", "FastAPI", "PostgreSQL", "Docker"],
            "learning_resources": ["Full-stack case studies", "Interview-focused project walkthrough practice"],
            "certifications": ["Full-stack developer path"],
            "projects": ["Ship one standout full-stack application with docs, tests, and demo video", "Prepare a system walkthrough deck"],
            "salary_india": "INR 8.0-14.0 LPA",
        },
    },
    "backend": {
        "starter_skills": ["python", "apis", "sql", "git", "backend fundamentals"],
        "total_time": "8-11 months",
        "route_options": [
            {
                "title": "API-first route",
                "duration": "7-9 months",
                "description": "Focus on server-side fundamentals, database work, and API design early.",
                "recommended": True,
            },
            {
                "title": "Full-stack bridge route",
                "duration": "9-11 months",
                "description": "Pair backend depth with enough frontend exposure to ship complete portfolio proof.",
                "recommended": False,
            },
        ],
        "steps": [
            {
                "title": "Software Development Intern",
                "time_estimate": "1-2 months",
                "timeline": "Month 1-2",
                "objective": "Strengthen coding habits, Git workflow, and basic scripting or API exposure.",
                "technical_skills": ["python", "git", "problem solving", "basic sql"],
                "soft_skills": ["learning velocity", "ownership", "communication"],
                "tools": ["Python", "Git", "VS Code"],
                "learning_resources": ["Python application fundamentals", "Git workflow practice"],
                "certifications": ["Python developer fundamentals"],
                "projects": ["Build a command-line CRUD tool", "Create a small data-processing script"],
                "salary_india": "INR 3.0-5.0 LPA",
            },
            {
                "title": "Junior Backend Developer",
                "time_estimate": "2-3 months",
                "timeline": "Month 3-5",
                "objective": "Build APIs, model data cleanly, and handle authentication and validation basics.",
                "technical_skills": ["rest api", "fastapi", "sql", "authentication"],
                "soft_skills": ["debugging", "documentation", "code review readiness"],
                "tools": ["FastAPI", "PostgreSQL", "Postman"],
                "learning_resources": ["API design patterns", "Database schema design basics"],
                "certifications": ["Back End Development and APIs Certification (freeCodeCamp)"],
                "projects": ["Build an auth-enabled CRUD API", "Document endpoints with examples and tests"],
                "salary_india": "INR 5.0-8.0 LPA",
            },
            {
                "title": "Backend Engineer",
                "time_estimate": "2-3 months",
                "timeline": "Month 6-8",
                "objective": "Improve service structure, testing, error handling, and deployment maturity.",
                "technical_skills": ["service architecture", "testing", "deployment", "performance basics"],
                "soft_skills": ["trade-off thinking", "ownership", "incident response"],
                "tools": ["FastAPI", "Docker", "PostgreSQL", "Render"],
                "learning_resources": ["Deployment workflow practice", "Testing and reliability guides"],
                "certifications": ["Docker or cloud fundamentals"],
                "projects": ["Deploy a production-style API", "Add monitoring, retries, and clean docs to a service"],
                "salary_india": "INR 7.0-11.0 LPA",
            },
        ],
        "target_template": {
            "time_estimate": "2-3 months",
            "timeline": "Month 9-11",
            "objective": "Demonstrate that you can build reliable backend services with production thinking.",
            "technical_skills": ["api design", "sql", "testing", "deployment", "debugging"],
            "soft_skills": ["clarity", "ownership", "cross-team communication"],
            "tools": ["FastAPI", "Docker", "PostgreSQL", "GitHub Actions"],
            "learning_resources": ["Backend case studies", "System design interview practice"],
            "certifications": ["Cloud practitioner basics"],
            "projects": ["Ship a deployed backend project with docs and tests", "Write an architecture walkthrough for one service"],
            "salary_india": "INR 8.0-14.0 LPA",
        },
    },
    "marketing": {
        "starter_skills": ["content writing", "seo", "campaign basics", "analytics", "communication"],
        "total_time": "6-9 months",
        "route_options": [
            {
                "title": "Content-to-growth route",
                "duration": "6-8 months",
                "description": "Start with content and social execution, then move into analytics and performance loops.",
                "recommended": True,
            },
            {
                "title": "Analytics-heavy route",
                "duration": "7-9 months",
                "description": "Use dashboards, attribution thinking, and campaign measurement as your differentiator.",
                "recommended": False,
            },
        ],
        "steps": [
            {
                "title": "Content Marketing Intern",
                "time_estimate": "1-2 months",
                "timeline": "Month 1-2",
                "objective": "Build execution discipline around content calendars and basic audience research.",
                "technical_skills": ["content writing", "social media", "market research", "basic seo"],
                "soft_skills": ["creativity", "consistency", "communication"],
                "tools": ["Canva", "Notion", "Google Docs"],
                "learning_resources": ["Content planning fundamentals", "SEO basics for marketers"],
                "certifications": ["Google SEO Fundamentals"],
                "projects": ["Create a one-month content calendar", "Audit and rewrite landing-page copy"],
                "salary_india": "INR 2.4-4.0 LPA",
            },
            {
                "title": "Marketing Executive",
                "time_estimate": "2-3 months",
                "timeline": "Month 3-5",
                "objective": "Run campaigns with better structure, reporting, and messaging feedback loops.",
                "technical_skills": ["campaign execution", "seo", "email marketing", "basic analytics"],
                "soft_skills": ["coordination", "copy clarity", "ownership"],
                "tools": ["Mailchimp", "Google Analytics", "Canva"],
                "learning_resources": ["Campaign reporting practice", "Email lifecycle basics"],
                "certifications": ["Google Analytics fundamentals"],
                "projects": ["Launch a mock lead-generation campaign", "Build a weekly marketing performance dashboard"],
                "salary_india": "INR 3.5-6.0 LPA",
            },
            {
                "title": "Growth Marketing Associate",
                "time_estimate": "2 months",
                "timeline": "Month 6-7",
                "objective": "Tie campaigns to funnel metrics, experiments, and clearer optimization decisions.",
                "technical_skills": ["funnel analysis", "a/b testing", "google analytics", "performance reporting"],
                "soft_skills": ["experiment thinking", "prioritization", "storytelling"],
                "tools": ["Google Analytics", "Looker Studio", "Meta Ads"],
                "learning_resources": ["Growth experimentation fundamentals", "Marketing dashboard design"],
                "certifications": ["Google Analytics certification prep"],
                "projects": ["Build a funnel dashboard", "Design an experiment tracker for paid and organic campaigns"],
                "salary_india": "INR 5.0-8.0 LPA",
            },
        ],
        "target_template": {
            "time_estimate": "2 months",
            "timeline": "Month 8-9",
            "objective": "Show that you can connect channel execution to measurable pipeline or revenue outcomes.",
            "technical_skills": ["analytics", "seo", "campaign strategy", "reporting", "experimentation"],
            "soft_skills": ["communication", "ownership", "decision making"],
            "tools": ["Google Analytics", "Looker Studio", "Mailchimp", "Ads Manager"],
            "learning_resources": ["Performance marketing case studies", "Experiment review practice"],
            "certifications": ["Google Analytics certification"],
            "projects": ["Create a full-funnel marketing case study", "Present a monthly growth review deck"],
            "salary_india": "INR 6.0-10.0 LPA",
        },
    },
    "finance": {
        "starter_skills": ["excel", "accounting", "financial analysis", "forecasting", "communication"],
        "total_time": "7-10 months",
        "route_options": [
            {
                "title": "Core finance route",
                "duration": "7-9 months",
                "description": "Strengthen accounting and Excel first, then move into modeling and business review work.",
                "recommended": True,
            },
            {
                "title": "Operations-to-finance route",
                "duration": "8-10 months",
                "description": "Use reporting and operational discipline as the bridge into analysis-heavy finance roles.",
                "recommended": False,
            },
        ],
        "steps": [
            {
                "title": "Accounts Executive",
                "time_estimate": "1-2 months",
                "timeline": "Month 1-2",
                "objective": "Build fluency in ledgers, reconciliations, and structured finance operations.",
                "technical_skills": ["accounting basics", "excel", "reconciliation", "financial records"],
                "soft_skills": ["accuracy", "discipline", "communication"],
                "tools": ["Excel", "Tally", "Google Sheets"],
                "learning_resources": ["Accounting refreshers", "Excel finance workflows"],
                "certifications": ["Excel Skills for Business"],
                "projects": ["Create a monthly reconciliation template", "Build an expense tracking workbook"],
                "salary_india": "INR 2.8-4.8 LPA",
            },
            {
                "title": "Financial Analyst",
                "time_estimate": "2-3 months",
                "timeline": "Month 3-5",
                "objective": "Move from records into variance review, insights, and decision-support reporting.",
                "technical_skills": ["financial analysis", "forecasting", "variance analysis", "reporting"],
                "soft_skills": ["presentation", "business thinking", "problem solving"],
                "tools": ["Excel", "PowerPoint", "ERP"],
                "learning_resources": ["Forecasting practice", "Financial storytelling drills"],
                "certifications": ["Financial Modeling for Beginners"],
                "projects": ["Build a revenue and cost model", "Create a monthly finance review deck"],
                "salary_india": "INR 4.5-7.5 LPA",
            },
            {
                "title": "Business Finance Associate",
                "time_estimate": "2 months",
                "timeline": "Month 6-7",
                "objective": "Connect finance outputs with business planning and management conversations.",
                "technical_skills": ["financial modeling", "forecasting", "business reviews", "scenario analysis"],
                "soft_skills": ["stakeholder management", "clarity", "ownership"],
                "tools": ["Excel", "Power BI", "ERP"],
                "learning_resources": ["Scenario modeling", "Business review deck preparation"],
                "certifications": ["Financial modeling certificate"],
                "projects": ["Build a three-scenario forecast model", "Create a KPI dashboard for leadership review"],
                "salary_india": "INR 6.0-9.5 LPA",
            },
        ],
        "target_template": {
            "time_estimate": "2-3 months",
            "timeline": "Month 8-10",
            "objective": "Be ready to support planning, forecasting, and decision making with structured finance analysis.",
            "technical_skills": ["financial modeling", "forecasting", "analysis", "excel", "business communication"],
            "soft_skills": ["clarity", "stakeholder communication", "ownership"],
            "tools": ["Excel", "Power BI", "ERP", "PowerPoint"],
            "learning_resources": ["Case-based finance analysis practice", "Interview-driven accounting refreshers"],
            "certifications": ["Financial modeling certificate"],
            "projects": ["Present a business finance case study", "Publish a finance dashboard and model pack"],
            "salary_india": "INR 7.0-12.0 LPA",
        },
    },
    "generic": {
        "starter_skills": ["communication", "problem solving", "excel", "documentation", "git"],
        "total_time": "6-9 months",
        "route_options": [
            {
                "title": "Practical bridge route",
                "duration": "6-9 months",
                "description": "Use adjacent entry-level roles plus visible project proof to move toward the target role with less risk.",
                "recommended": True,
            }
        ],
        "steps": [
            {
                "title": "Operations Assistant",
                "time_estimate": "1-2 months",
                "timeline": "Month 1-2",
                "objective": "Strengthen execution discipline, stakeholder communication, and process ownership.",
                "technical_skills": ["excel", "documentation", "process basics", "communication"],
                "soft_skills": ["reliability", "organization", "adaptability"],
                "tools": ["Excel", "Google Workspace", "Notion"],
                "learning_resources": ["Professional communication basics", "Process improvement exercises"],
                "certifications": ["Foundational productivity tools"],
                "projects": ["Document and improve one workflow", "Create a simple reporting tracker"],
                "salary_india": "INR 2.5-4.5 LPA",
            },
            {
                "title": "Coordinator",
                "time_estimate": "2-3 months",
                "timeline": "Month 3-5",
                "objective": "Own a repeatable workflow, communicate status clearly, and show dependable delivery.",
                "technical_skills": ["reporting", "workflow management", "analysis basics", "documentation"],
                "soft_skills": ["ownership", "clarity", "follow-through"],
                "tools": ["Excel", "Notion", "Project tracker"],
                "learning_resources": ["Workflow planning", "Basic analysis and presentation"],
                "certifications": ["Project coordination basics"],
                "projects": ["Build a recurring status dashboard", "Present a process-improvement mini case study"],
                "salary_india": "INR 3.5-6.0 LPA",
            },
            {
                "title": "Specialist",
                "time_estimate": "2 months",
                "timeline": "Month 6-7",
                "objective": "Develop deeper task ownership in the closest adjacent area to the final target role.",
                "technical_skills": ["specialized workflow", "analysis", "tools fluency", "problem solving"],
                "soft_skills": ["prioritization", "ownership", "communication"],
                "tools": ["Role-specific tools", "Excel", "Documentation stack"],
                "learning_resources": ["Guided skill specialization", "Role-specific practice projects"],
                "certifications": ["Target-role guided certification"],
                "projects": ["Ship a small portfolio proof aligned to the target role", "Write a concise case study"],
                "salary_india": "INR 4.5-7.5 LPA",
            },
        ],
        "target_template": {
            "time_estimate": "2 months",
            "timeline": "Month 8-9",
            "objective": "Package your adjacent experience, proof of work, and role-specific skills into a credible transition story.",
            "technical_skills": ["role fundamentals", "analysis", "problem solving", "communication", "documentation"],
            "soft_skills": ["ownership", "learning agility", "collaboration"],
            "tools": ["Role-specific tools", "Documentation stack", "Portfolio platform"],
            "learning_resources": ["Target-role fundamentals", "Interview and case-study practice"],
            "certifications": ["Target-role guided certification"],
            "projects": ["Build one strong role-aligned portfolio proof", "Create a concise transition deck or case study"],
            "salary_india": "INR 5.0-8.5 LPA",
        },
    },
    "ai_ml": {'starter_skills': ['python', 'statistics', 'pandas', 'numpy', 'scikit-learn', 'sql'],
     'total_time': '9-12 months',
     'route_options': [{'title': 'Applied ML route',
                        'duration': '9-10 months',
                        'description': 'Classical machine learning first, then one deep learning stack, so you '
                                       'can explain models and ship them.',
                        'recommended': True},
                       {'title': 'LLM application route',
                        'duration': '8-10 months',
                        'description': 'Start from APIs, prompting and retrieval so you can build LLM products '
                                       'early, then backfill the model maths.',
                        'recommended': False},
                       {'title': 'Research-leaning route',
                        'duration': '11-12 months',
                        'description': 'Heavier maths, papers and experiments for roles that expect model '
                                       'reading and evaluation depth.',
                        'recommended': False}],
     'steps': [{'title': 'Python and Data Foundations',
                'time_estimate': '2 months',
                'timeline': 'Month 1-2',
                'objective': 'Become fluent in Python data work: loading, cleaning, plotting and explaining a '
                             'dataset.',
                'technical_skills': ['python', 'pandas', 'numpy', 'matplotlib', 'sql'],
                'soft_skills': ['problem framing', 'documentation', 'curiosity'],
                'tools': ['Jupyter', 'pandas', 'PostgreSQL'],
                'learning_resources': ['Python for Data Analysis walkthrough', 'SQL practice sets'],
                'certifications': ['Kaggle Python micro-course'],
                'projects': ['Clean a public dataset and publish a notebook with three findings'],
                'salary_india': 'INR 3.0-5.0 LPA'},
               {'title': 'Classical Machine Learning',
                'time_estimate': '3 months',
                'timeline': 'Month 3-5',
                'objective': 'Train, tune and honestly evaluate models on tabular data, and explain the '
                             'trade-offs in plain words.',
                'technical_skills': ['machine learning',
                                     'scikit-learn',
                                     'feature engineering',
                                     'model evaluation'],
                'soft_skills': ['experiment discipline', 'clear writing'],
                'tools': ['scikit-learn', 'GitHub', 'MLflow basics'],
                'learning_resources': ['Hands-on ML with Scikit-Learn, Keras and TensorFlow (selected chapters)'],
                'certifications': ['Google Machine Learning Crash Course'],
                'projects': ['Churn prediction project with a proper train/validation split and error analysis'],
                'salary_india': 'INR 5.0-9.0 LPA'},
               {'title': 'Deep Learning and NLP',
                'time_estimate': '3 months',
                'timeline': 'Month 6-8',
                'objective': 'Move to neural networks for text and vision, and fine-tune a small pretrained '
                             'model end to end.',
                'technical_skills': ['deep learning', 'pytorch', 'nlp', 'transformers', 'hugging face'],
                'soft_skills': ['patience with experiments', 'reading papers'],
                'tools': ['PyTorch', 'Hugging Face', 'Colab'],
                'learning_resources': ['PyTorch fundamentals', 'Hugging Face course'],
                'certifications': ['DeepLearning.AI deep learning specialisation'],
                'projects': ['Fine-tune a small transformer for classification and report the confusion matrix'],
                'salary_india': 'INR 7.0-14.0 LPA'}],
     'target_template': {'title': 'AI/ML Engineer',
                         'time_estimate': '3 months',
                         'timeline': 'Month 9-12',
                         'objective': 'Ship a model as a service with monitoring, and be able to defend every '
                                      'design choice in an interview.',
                         'technical_skills': ['mlops', 'model deployment', 'vector database', 'docker', 'api'],
                         'soft_skills': ['stakeholder communication', 'prioritisation'],
                         'tools': ['Docker', 'FastAPI', 'MLflow', 'Render'],
                         'learning_resources': ['Designing Machine Learning Systems (selected chapters)',
                                                'MLOps zoomcamp'],
                         'certifications': ['AWS Machine Learning Specialty (optional)'],
                         'projects': ['Deploy a model API with logging and a simple drift check'],
                         'salary_india': 'INR 8.0-18.0 LPA'}},
    "security": {'starter_skills': ['networking', 'linux', 'security basics', 'python', 'operating systems'],
     'total_time': '9-12 months',
     'route_options': [{'title': 'SOC analyst route',
                        'duration': '8-10 months',
                        'description': 'Start in a security operations centre reading alerts, then move into '
                                       'detection engineering.',
                        'recommended': True},
                       {'title': 'Application security route',
                        'duration': '9-11 months',
                        'description': 'Web security and code review first, for product companies that test '
                                       'their own applications.',
                        'recommended': False},
                       {'title': 'Offensive security route',
                        'duration': '10-12 months',
                        'description': 'Penetration testing and labs, slower to first job but strong for '
                                       'consulting and red-team roles.',
                        'recommended': False}],
     'steps': [{'title': 'Networking and Linux Foundations',
                'time_estimate': '2-3 months',
                'timeline': 'Month 1-3',
                'objective': 'Understand how traffic moves and how to investigate a Linux host from the command '
                             'line.',
                'technical_skills': ['networking', 'linux', 'tcp/ip', 'operating systems'],
                'soft_skills': ['methodical thinking', 'note keeping'],
                'tools': ['Wireshark', 'Linux VM', 'VirtualBox'],
                'learning_resources': ['Professor Messer Network+ videos', 'Linux Journey'],
                'certifications': ['CompTIA Network+ (optional)'],
                'projects': ['Capture and explain a real HTTP and DNS exchange',
                             'Write a Linux hardening checklist'],
                'salary_india': 'INR 2.5-4.5 LPA'},
               {'title': 'Security Fundamentals and Web Security',
                'time_estimate': '3 months',
                'timeline': 'Month 4-6',
                'objective': 'Learn the attack surface of a web app and the defensive controls that actually '
                             'stop it.',
                'technical_skills': ['security', 'owasp', 'burp suite', 'vulnerability assessment'],
                'soft_skills': ['ethical judgement', 'clear reporting'],
                'tools': ['Burp Suite Community', 'OWASP ZAP', 'TryHackMe'],
                'learning_resources': ['OWASP Top 10', 'PortSwigger Web Security Academy'],
                'certifications': ['eJPT or Google Cybersecurity Certificate'],
                'projects': ['Audit a deliberately vulnerable app and write a findings report with severity '
                             'ratings'],
                'salary_india': 'INR 4.0-7.0 LPA'},
               {'title': 'Detection and Incident Response',
                'time_estimate': '3 months',
                'timeline': 'Month 7-9',
                'objective': 'Read logs like an analyst: build detections, triage alerts and write an incident '
                             'timeline.',
                'technical_skills': ['siem tools', 'splunk', 'incident response', 'threat modelling'],
                'soft_skills': ['calm under pressure', 'handover discipline'],
                'tools': ['Splunk Free', 'Elastic', 'MITRE ATT&CK'],
                'learning_resources': ['Splunk free training', 'Blue Team Labs Online'],
                'certifications': ['Splunk Core Certified User'],
                'projects': ['Build three detections against a sample log set and document false positives'],
                'salary_india': 'INR 5.0-9.0 LPA'}],
     'target_template': {'title': 'Cybersecurity Analyst',
                         'time_estimate': '3 months',
                         'timeline': 'Month 10-12',
                         'objective': 'Own a detection area end to end and be interview-ready on OWASP, MITRE '
                                      'ATT&CK and incident write-ups.',
                         'technical_skills': ['cybersecurity',
                                              'siem tools',
                                              'incident response',
                                              'python',
                                              'iam policies'],
                         'soft_skills': ['stakeholder briefing', 'written clarity'],
                         'tools': ['Splunk', 'Wireshark', 'Python'],
                         'learning_resources': ['Detection engineering notes', 'Purple team exercises'],
                         'certifications': ['CompTIA Security+ (if budget allows)'],
                         'projects': ['Publish a home-lab incident report and a detection rule pack'],
                         'salary_india': 'INR 6.0-12.0 LPA'}},
    "qa": {'starter_skills': ['testing basics', 'test cases', 'sql', 'api testing', 'communication'],
     'total_time': '6-9 months',
     'route_options': [{'title': 'Manual to automation route',
                        'duration': '6-8 months',
                        'description': 'Start with manual testing discipline, then automate the same cases - the '
                                       'usual Indian hiring path.',
                        'recommended': True},
                       {'title': 'Automation-first route',
                        'duration': '6-8 months',
                        'description': 'Go straight to code-based testing if you already write some JavaScript '
                                       'or Python.',
                        'recommended': False},
                       {'title': 'API and performance route',
                        'duration': '8-9 months',
                        'description': 'API and load testing depth for product companies with heavy backend '
                                       'traffic.',
                        'recommended': False}],
     'steps': [{'title': 'Testing Fundamentals',
                'time_estimate': '2 months',
                'timeline': 'Month 1-2',
                'objective': 'Write test cases that find real defects, and report bugs so a developer can '
                             'reproduce them first time.',
                'technical_skills': ['testing', 'test cases', 'manual testing', 'sql'],
                'soft_skills': ['attention to detail', 'clear bug writing'],
                'tools': ['Jira', 'TestRail', 'Excel'],
                'learning_resources': ['ISTQB foundation syllabus', 'SQL practice'],
                'certifications': ['ISTQB Foundation Level (optional)'],
                'projects': ['Write a full test plan and 30 test cases for a real public website'],
                'salary_india': 'INR 2.5-4.5 LPA'},
               {'title': 'UI and API Automation',
                'time_estimate': '3 months',
                'timeline': 'Month 3-5',
                'objective': 'Automate the same cases with a real framework and make the suite trustworthy.',
                'technical_skills': ['test automation', 'selenium', 'playwright', 'api testing', 'pytest'],
                'soft_skills': ['debugging patience', 'code hygiene'],
                'tools': ['Playwright', 'Selenium', 'Postman'],
                'learning_resources': ['Playwright documentation', 'API testing with Postman'],
                'certifications': ['ISTQB Advanced Test Automation Engineer (optional)'],
                'projects': ['Build a UI and API test suite for a public demo app with reports in CI'],
                'salary_india': 'INR 4.0-8.0 LPA'},
               {'title': 'CI, Performance and Quality Ownership',
                'time_estimate': '2-3 months',
                'timeline': 'Month 6-8',
                'objective': 'Run tests in a pipeline, add load tests, and talk about quality risk in release '
                             'decisions.',
                'technical_skills': ['ci/cd', 'github actions', 'performance testing', 'regression testing'],
                'soft_skills': ['risk judgement', 'release communication'],
                'tools': ['GitHub Actions', 'JMeter', 'Grafana'],
                'learning_resources': ['GitHub Actions quickstart', 'JMeter basics'],
                'certifications': ['ISTQB Agile Tester (optional)'],
                'projects': ['Add the suite to GitHub Actions and publish a simple performance baseline'],
                'salary_india': 'INR 5.0-10.0 LPA'}],
     'target_template': {'title': 'QA/Test Engineer',
                         'time_estimate': '2-3 months',
                         'timeline': 'Month 9',
                         'objective': 'Be the person a team trusts to say whether a release is safe, with '
                                      'automation you maintain.',
                         'technical_skills': ['test automation', 'playwright', 'api testing', 'ci/cd', 'sql'],
                         'soft_skills': ['ownership', 'clear reporting'],
                         'tools': ['Playwright', 'GitHub Actions', 'Jira'],
                         'learning_resources': ['Test design patterns', 'Flaky test debugging'],
                         'certifications': ['None required'],
                         'projects': ['Publish an open-source test framework template with a README'],
                         'salary_india': 'INR 6.0-12.0 LPA'}},
    "mobile": {'starter_skills': ['programming basics', 'mobile ui', 'git', 'api basics', 'debugging'],
     'total_time': '7-10 months',
     'route_options': [{'title': 'Flutter route',
                        'duration': '7-9 months',
                        'description': 'One codebase for Android and iOS, fastest path to a shippable portfolio '
                                       'app.',
                        'recommended': True},
                       {'title': 'Native Android route',
                        'duration': '8-10 months',
                        'description': 'Kotlin and Jetpack Compose for companies hiring Android specialists.',
                        'recommended': False},
                       {'title': 'React Native route',
                        'duration': '7-9 months',
                        'description': 'Reuse JavaScript skills if you already know React and want mobile '
                                       'quickly.',
                        'recommended': False}],
     'steps': [{'title': 'Language and UI Foundations',
                'time_estimate': '2-3 months',
                'timeline': 'Month 1-3',
                'objective': 'Learn one mobile language properly and build static screens that look intentional '
                             'on a real phone.',
                'technical_skills': ['mobile ui', 'flutter', 'android', 'git'],
                'soft_skills': ['design sense', 'consistency'],
                'tools': ['Flutter', 'Android Studio', 'Figma'],
                'learning_resources': ['Flutter codelabs', 'Material 3 guidelines'],
                'certifications': ['None required'],
                'projects': ["Rebuild a popular app's three screens from a screenshot"],
                'salary_india': 'INR 2.5-5.0 LPA'},
               {'title': 'State, Storage and APIs',
                'time_estimate': '3 months',
                'timeline': 'Month 4-6',
                'objective': 'Make the app real: state management, local storage, network calls, loading and '
                             'error states.',
                'technical_skills': ['api', 'firebase', 'state management', 'json'],
                'soft_skills': ['debugging discipline', 'scope control'],
                'tools': ['Firebase', 'Postman', 'Flutter DevTools'],
                'learning_resources': ['Firebase quickstarts', 'REST API fundamentals'],
                'certifications': ['Google Associate Android Developer (optional)'],
                'projects': ['Ship an app that reads a public API, caches results and handles offline'],
                'salary_india': 'INR 4.0-8.0 LPA'},
               {'title': 'Release, Testing and Store Presence',
                'time_estimate': '2-3 months',
                'timeline': 'Month 7-9',
                'objective': 'Take an app from code to a signed build on a store or internal track, with tests '
                             'and crash reporting.',
                'technical_skills': ['testing', 'ci/cd', 'firebase', 'performance testing'],
                'soft_skills': ['release planning', 'user empathy'],
                'tools': ['Play Console', 'GitHub Actions', 'Sentry'],
                'learning_resources': ['Play Store publishing guide', 'Mobile testing basics'],
                'certifications': ['None required'],
                'projects': ['Publish an app to Play internal testing and add crash reporting'],
                'salary_india': 'INR 5.0-10.0 LPA'}],
     'target_template': {'title': 'Mobile App Developer',
                         'time_estimate': '2-3 months',
                         'timeline': 'Month 10',
                         'objective': 'Be ready to join a mobile team: one shipped app, clean state handling and '
                                      'a store release under your belt.',
                         'technical_skills': ['flutter', 'android', 'ios development', 'api', 'testing'],
                         'soft_skills': ['code review habits', 'estimation'],
                         'tools': ['Flutter', 'Git', 'Play Console'],
                         'learning_resources': ['Clean architecture for mobile', 'Store release checklists'],
                         'certifications': ['None required'],
                         'projects': ['Maintain a public app repository with screenshots and a changelog'],
                         'salary_india': 'INR 6.0-14.0 LPA'}},
    "data_engineering": {'starter_skills': ['python', 'sql', 'data modeling', 'linux', 'git'],
     'total_time': '8-11 months',
     'route_options': [{'title': 'SQL and pipeline route',
                        'duration': '8-9 months',
                        'description': 'Warehouse-first: strong SQL and modelling, then orchestration - the most '
                                       'common entry path.',
                        'recommended': True},
                       {'title': 'Streaming route',
                        'duration': '9-11 months',
                        'description': 'Kafka and real-time processing for product companies with event data.',
                        'recommended': False},
                       {'title': 'Analytics engineering route',
                        'duration': '8-10 months',
                        'description': 'dbt-style transformation work close to analysts, easier bridge from a '
                                       'data analyst background.',
                        'recommended': False}],
     'steps': [{'title': 'SQL and Data Modelling',
                'time_estimate': '2-3 months',
                'timeline': 'Month 1-3',
                'objective': 'Design tables that answer real questions, and write SQL that stays readable at '
                             'scale.',
                'technical_skills': ['sql', 'data modeling', 'data warehouse', 'python'],
                'soft_skills': ['precision', 'documentation'],
                'tools': ['PostgreSQL', 'BigQuery sandbox', 'DBeaver'],
                'learning_resources': ['Mode SQL tutorial', 'Kimball dimensional modelling basics'],
                'certifications': ['Google Cloud Digital Leader (optional)'],
                'projects': ['Model a small warehouse for an e-commerce dataset with fact and dimension tables'],
                'salary_india': 'INR 3.0-6.0 LPA'},
               {'title': 'Batch Pipelines and Orchestration',
                'time_estimate': '3 months',
                'timeline': 'Month 4-6',
                'objective': 'Build scheduled pipelines that reload safely, fail loudly and can be re-run '
                             'without duplicates.',
                'technical_skills': ['etl', 'airflow', 'spark', 'data pipeline', 'python'],
                'soft_skills': ['reliability mindset', 'incident notes'],
                'tools': ['Airflow', 'Spark', 'Docker'],
                'learning_resources': ['Airflow tutorials', 'Spark fundamentals'],
                'certifications': ['Databricks Data Engineer Associate (optional)'],
                'projects': ['Build an end-to-end batch pipeline with idempotent loads and a failure alert'],
                'salary_india': 'INR 5.0-10.0 LPA'},
               {'title': 'Streaming and Warehouse Tools',
                'time_estimate': '2-3 months',
                'timeline': 'Month 7-9',
                'objective': 'Add event data and modern warehouse tooling so you can work in either batch or '
                             'streaming teams.',
                'technical_skills': ['kafka', 'dbt', 'snowflake', 'bigquery', 'ci/cd'],
                'soft_skills': ['trade-off judgement', 'collaboration with analysts'],
                'tools': ['Kafka', 'dbt', 'Snowflake trial'],
                'learning_resources': ['Confluent Kafka 101', 'dbt fundamentals'],
                'certifications': ['dbt Analytics Engineering (optional)'],
                'projects': ['Stream events into a warehouse and expose a dbt model with tests'],
                'salary_india': 'INR 6.0-12.0 LPA'}],
     'target_template': {'title': 'Data Engineer',
                         'time_estimate': '2 months',
                         'timeline': 'Month 10-11',
                         'objective': 'Own a pipeline end to end: source to warehouse, tested, scheduled and '
                                      'documented.',
                         'technical_skills': ['etl', 'airflow', 'spark', 'dbt', 'data warehouse'],
                         'soft_skills': ['ownership', 'cost awareness'],
                         'tools': ['Airflow', 'dbt', 'BigQuery'],
                         'learning_resources': ['Data engineering design patterns', 'Warehouse cost control'],
                         'certifications': ['None required'],
                         'projects': ['Publish a reference pipeline repository with a data dictionary'],
                         'salary_india': 'INR 7.0-15.0 LPA'}},
    "cloud": {'starter_skills': ['linux', 'networking', 'git', 'one cloud provider', 'scripting'],
     'total_time': '7-10 months',
     'route_options': [{'title': 'Cloud support to engineering route',
                        'duration': '7-9 months',
                        'description': 'Start from cloud support and operations, then move into infrastructure '
                                       'engineering.',
                        'recommended': True},
                       {'title': 'Infrastructure as code route',
                        'duration': '8-10 months',
                        'description': 'Terraform and CI/CD first for teams that treat infrastructure like '
                                       'software.',
                        'recommended': False},
                       {'title': 'Platform and reliability route',
                        'duration': '9-10 months',
                        'description': 'Kubernetes and observability depth for SRE-flavoured roles.',
                        'recommended': False}],
     'steps': [{'title': 'Linux, Networking and One Provider',
                'time_estimate': '2-3 months',
                'timeline': 'Month 1-3',
                'objective': 'Get comfortable on a Linux box and pass a first cloud fundamentals exam on one '
                             'provider only.',
                'technical_skills': ['linux', 'networking', 'aws', 'git'],
                'soft_skills': ['careful change habits', 'note keeping'],
                'tools': ['AWS free tier', 'Linux VM', 'SSH'],
                'learning_resources': ['AWS Cloud Practitioner essentials', 'Linux command line basics'],
                'certifications': ['AWS Cloud Practitioner'],
                'projects': ['Host a small app on a free-tier VM and document every step'],
                'salary_india': 'INR 3.0-5.5 LPA'},
               {'title': 'Containers and CI/CD',
                'time_estimate': '2-3 months',
                'timeline': 'Month 4-6',
                'objective': 'Package an app in Docker, run it on a cluster, and automate build and deploy.',
                'technical_skills': ['docker', 'kubernetes', 'ci/cd', 'github actions'],
                'soft_skills': ['automation mindset', 'debugging'],
                'tools': ['Docker', 'Kubernetes', 'GitHub Actions'],
                'learning_resources': ['Docker and Kubernetes basics', 'GitHub Actions workflows'],
                'certifications': ['AWS Solutions Architect Associate (optional)'],
                'projects': ['Deploy the same app three ways: VM, container, cluster - with a pipeline'],
                'salary_india': 'INR 5.0-9.0 LPA'},
               {'title': 'Infrastructure as Code and Observability',
                'time_estimate': '2-3 months',
                'timeline': 'Month 7-9',
                'objective': 'Define environments in code, watch them with metrics and logs, and keep costs '
                             'sane.',
                'technical_skills': ['terraform', 'observability', 'prometheus', 'grafana', 'cloud architecture'],
                'soft_skills': ['cost awareness', 'on-call discipline'],
                'tools': ['Terraform', 'Prometheus', 'Grafana'],
                'learning_resources': ['Terraform up and running', 'Prometheus fundamentals'],
                'certifications': ['HashiCorp Terraform Associate (optional)'],
                'projects': ['Build a Terraform environment with dashboards and a teardown script'],
                'salary_india': 'INR 6.0-12.0 LPA'}],
     'target_template': {'title': 'Cloud Engineer',
                         'time_estimate': '2-3 months',
                         'timeline': 'Month 10',
                         'objective': 'Run a small production-like environment confidently: deploy, observe, '
                                      'secure and roll back.',
                         'technical_skills': ['terraform', 'kubernetes', 'ci/cd', 'observability', 'security'],
                         'soft_skills': ['incident communication', 'documentation'],
                         'tools': ['Terraform', 'Kubernetes', 'Grafana'],
                         'learning_resources': ['SRE workbook (selected chapters)'],
                         'certifications': ['None required'],
                         'projects': ['Publish an infrastructure repository with a runbook and cost estimate'],
                         'salary_india': 'INR 7.0-15.0 LPA'}},
    "systems": {'starter_skills': ['c programming', 'operating systems', 'linux', 'networking', 'debugging'],
     'total_time': '9-12 months',
     'route_options': [{'title': 'Embedded firmware route',
                        'duration': '9-11 months',
                        'description': 'Microcontrollers and RTOS first, the classic path into embedded product '
                                       'companies.',
                        'recommended': True},
                       {'title': 'Systems software route',
                        'duration': '10-12 months',
                        'description': 'C, operating systems and drivers for platform and kernel-adjacent roles.',
                        'recommended': False},
                       {'title': 'Validation and test route',
                        'duration': '8-10 months',
                        'description': 'Hardware validation and board bring-up testing for semiconductor '
                                       'companies.',
                        'recommended': False}],
     'steps': [{'title': 'C, Memory and Operating Systems',
                'time_estimate': '3 months',
                'timeline': 'Month 1-3',
                'objective': 'Write C that respects memory, and understand processes, threads, scheduling and '
                             'interrupts.',
                'technical_skills': ['c', 'operating systems', 'linux', 'debugging'],
                'soft_skills': ['patience', 'precision'],
                'tools': ['GCC', 'GDB', 'Linux'],
                'learning_resources': ['The C Programming Language (selected chapters)',
                                       'Operating Systems: Three Easy Pieces'],
                'certifications': ['None required'],
                'projects': ['Write a small shell in C with pipes and redirection'],
                'salary_india': 'INR 3.0-5.5 LPA'},
               {'title': 'Microcontrollers and RTOS',
                'time_estimate': '3 months',
                'timeline': 'Month 4-6',
                'objective': 'Get real hardware doing real work: GPIO, timers, interrupts, serial and a two-task '
                             'RTOS project.',
                'technical_skills': ['embedded c', 'microcontrollers', 'rtos', 'firmware'],
                'soft_skills': ['hardware debugging', 'careful testing'],
                'tools': ['STM32 or ESP32 board', 'FreeRTOS', 'Logic analyser'],
                'learning_resources': ['Mastering STM32 tutorials', 'FreeRTOS documentation'],
                'certifications': ['None required'],
                'projects': ['Build a sensor logger with a scheduler and an interrupt-driven input'],
                'salary_india': 'INR 4.0-8.0 LPA'},
               {'title': 'Interfaces, Validation and Reliability',
                'time_estimate': '3 months',
                'timeline': 'Month 7-9',
                'objective': 'Work with buses and real constraints: I2C, SPI, UART, power, timing and long-run '
                             'reliability.',
                'technical_skills': ['networking', 'device drivers', 'operating systems', 'testing'],
                'soft_skills': ['system thinking', 'documentation'],
                'tools': ['Oscilloscope', 'Wireshark', 'Git'],
                'learning_resources': ['Embedded interface basics', 'Board bring-up checklists'],
                'certifications': ['None required'],
                'projects': ['Bring up two peripherals on one board and document the timing measurements'],
                'salary_india': 'INR 5.0-10.0 LPA'}],
     'target_template': {'title': 'Systems Engineer',
                         'time_estimate': '3 months',
                         'timeline': 'Month 10-12',
                         'objective': 'Be interview-ready on C internals, one RTOS and one interface family, '
                                      'with a board project to show.',
                         'technical_skills': ['embedded c', 'rtos', 'firmware', 'linux', 'debugging'],
                         'soft_skills': ['root-cause discipline', 'cross-team reporting'],
                         'tools': ['STM32', 'FreeRTOS', 'GDB'],
                         'learning_resources': ['Embedded systems design notes'],
                         'certifications': ['None required'],
                         'projects': ['Publish a firmware repository with schematics and a demo video'],
                         'salary_india': 'INR 6.0-13.0 LPA'}},
}


FAMILY_BLUEPRINTS.update({
    "vlsi": {
        "starter_skills": ["digital electronics", "verilog", "c", "linux", "python"],
        "total_time": "9-12 months",
        "route_options": [
            {
                "title": "RTL design route",
                "duration": "9-10 months",
                "description": "Digital design and Verilog first, then synthesizable RTL and timing closure on small blocks. The shortest path to a design offer.",
                "recommended": True,
            },
            {
                "title": "Verification route",
                "duration": "9-11 months",
                "description": "SystemVerilog and UVM from the start; you build testbenches, coverage and regressions rather than RTL.",
                "recommended": False,
            },
            {
                "title": "Physical design route",
                "duration": "10-12 months",
                "description": "Synthesis, floorplanning and place-and-route on an open PDK, with timing and DRC signoff as the goal.",
                "recommended": False,
            },
        ],
        "steps": [
            {
                "title": "Digital Design Foundations",
                "time_estimate": "2 months",
                "timeline": "Month 1-2",
                "objective": "Become fluent in what a gate, a flop and a clock actually do, and read a datasheet without guessing.",
                "technical_skills": ["digital electronics", "cmos", "verilog", "linux"],
                "soft_skills": ["problem decomposition", "careful reading", "documentation"],
                "tools": ["Icarus Verilog", "GTKWave", "Linux shell"],
                "learning_resources": ["HDLBits practice sets", "Digital Design by Morris Mano, chapters 1-4"],
                "certifications": ["HDLBits completion"],
                "projects": ["Build and simulate an 8-bit ALU and a synchronous FIFO in Verilog"],
                "salary_india": "INR 3.0-5.0 LPA",
            },
            {
                "title": "RTL Coding and Simulation",
                "time_estimate": "2-3 months",
                "timeline": "Month 3-5",
                "objective": "Write synthesizable RTL for a real block and prove it with a self-checking testbench, not waveforms by eye.",
                "technical_skills": ["verilog", "systemverilog", "testbench", "static timing analysis"],
                "soft_skills": ["test discipline", "clear naming", "debugging patience"],
                "tools": ["Vivado or Quartus", "Verilator", "GTKWave"],
                "learning_resources": ["Verification-first RTL tutorials", "OpenTitan block walkthroughs"],
                "certifications": ["Vivado design flow badge"],
                "projects": ["Write synthesizable RTL for an AXI-lite peripheral with a self-checking testbench"],
                "salary_india": "INR 4.5-7.5 LPA",
            },
            {
                "title": "Verification with SystemVerilog and UVM",
                "time_estimate": "3 months",
                "timeline": "Month 6-8",
                "objective": "Build a constrained-random environment with functional coverage, so bugs are found by the bench and not by the customer.",
                "technical_skills": ["systemverilog", "uvm", "testbench", "formal verification"],
                "soft_skills": ["structured thinking", "written bug reports", "peer review"],
                "tools": ["Questa or VCS (Verilator and cocotb for a free path)", "Git"],
                "learning_resources": ["UVM cookbook chapters 1-6", "cocotb tutorials"],
                "certifications": ["Verification academy UVM track"],
                "projects": ["Build a UVM environment for a small SoC block with functional coverage above 90 percent"],
                "salary_india": "INR 6.0-10.0 LPA",
            },
            {
                "title": "Synthesis, Timing and Physical Design",
                "time_estimate": "3 months",
                "timeline": "Month 9-11",
                "objective": "Take a block from RTL to GDSII on an open PDK and explain every timing path that fails.",
                "technical_skills": ["synthesis", "static timing analysis", "floorplanning", "place and route", "physical design", "tcl"],
                "soft_skills": ["constraint thinking", "systematic signoff", "documentation"],
                "tools": ["Yosys", "OpenROAD", "OpenLane", "Sky130 PDK"],
                "learning_resources": ["OpenLane documentation", "Sky130 workshop notebooks"],
                "certifications": ["OpenROAD flow training"],
                "projects": ["Take one RTL block through synthesis to GDSII on Sky130 and close timing at the target clock"],
                "salary_india": "INR 7.0-12.0 LPA",
            },
            {
                "title": "Interview and Tape-out Readiness",
                "time_estimate": "1-2 months",
                "timeline": "Month 12",
                "objective": "Turn the portfolio into interview answers: what you built, what broke, how you debugged it, what you would do differently.",
                "technical_skills": ["dft", "scan insertion", "formal verification", "documentation"],
                "soft_skills": ["explaining trade-offs", "interview practice", "storytelling from evidence"],
                "tools": ["Git", "LaTeX or Markdown portfolio", "Timing report tooling"],
                "learning_resources": ["ASIC interview question banks", "DFT fundamentals primer"],
                "certifications": ["Cadence or Synopsys learning paths (free tier)"],
                "projects": ["Publish a portfolio with one block, its testbench, timing report and layout screenshots"],
                "salary_india": "INR 9.0-16.0 LPA",
            },
        ],
        "target_template": {
            "title": "VLSI Engineer",
            "time_estimate": "1 month",
            "timeline": "Final month",
            "objective": "Hold your own in a silicon interview: explain your block, its timing, its verification and what you would fix.",
            "technical_skills": ["static timing analysis", "systemverilog", "uvm", "physical design", "dft"],
            "soft_skills": ["trade-off reasoning", "clear explanation", "ownership"],
            "tools": ["Git", "Vivado or Quartus", "OpenROAD", "Waveform viewers"],
            "learning_resources": ["ASIC design interview question banks", "Tape-out postmortems"],
            "certifications": ["Cadence or Synopsys learning path"],
            "projects": ["One RTL block with testbench, timing report and layout in a single portfolio page"],
            "salary_india": "INR 9.0-16.0 LPA",
        },
    },
    "embedded_hardware": {
        "starter_skills": ["c", "microcontrollers", "electronics", "embedded c", "linux"],
        "total_time": "8-11 months",
        "route_options": [
            {
                "title": "Firmware route",
                "duration": "8-10 months",
                "description": "Bare-metal C, drivers and an RTOS, with hardware debugging on a real board. The most common entry into embedded teams.",
                "recommended": True,
            },
            {
                "title": "Hardware and PCB route",
                "duration": "8-10 months",
                "description": "Schematic, layout and bring-up first, so you can own a board from netlist to working prototype.",
                "recommended": False,
            },
            {
                "title": "Connected products and IoT route",
                "duration": "8-10 months",
                "description": "Firmware plus cloud plumbing: sensors, wireless protocols and a dashboard someone can actually use.",
                "recommended": False,
            },
        ],
        "steps": [
            {
                "title": "Electronics and C Foundations",
                "time_estimate": "2 months",
                "timeline": "Month 1-2",
                "objective": "Read a schematic, use a multimeter and oscilloscope, and write C that talks to a pin.",
                "technical_skills": ["circuit design", "digital electronics", "c", "microcontrollers"],
                "soft_skills": ["safety habits", "meticulous notes", "curiosity"],
                "tools": ["Arduino or STM32 Nucleo", "Multimeter", "Oscilloscope"],
                "learning_resources": ["Embedded C basics", "Make: Electronics chapters 1-3"],
                "certifications": ["Arduino fundamentals certificate"],
                "projects": ["Blink an LED, read one sensor and drive a motor, all from your own C code"],
                "salary_india": "INR 2.5-4.5 LPA",
            },
            {
                "title": "Bare-metal Firmware",
                "time_estimate": "2-3 months",
                "timeline": "Month 3-5",
                "objective": "Write drivers from the datasheet: GPIO, UART, I2C, interrupts and timers, with no library hiding the registers.",
                "technical_skills": ["embedded c", "firmware", "microcontrollers", "serial protocols", "hardware debugging"],
                "soft_skills": ["reading datasheets", "defensive coding", "debugging patience"],
                "tools": ["STM32CubeIDE", "Logic analyzer", "gdb"],
                "learning_resources": ["STM32 reference manual, GPIO and I2C chapters", "Bare-metal tutorials"],
                "certifications": ["STM32 certification track (optional)"],
                "projects": ["Write a bare-metal I2C sensor driver with interrupt-driven sampling and a UART console"],
                "salary_india": "INR 4.0-6.5 LPA",
            },
            {
                "title": "RTOS and Embedded Linux",
                "time_estimate": "2-3 months",
                "timeline": "Month 6-7",
                "objective": "Split work into tasks with real priorities, then move up to Linux on a single-board computer.",
                "technical_skills": ["rtos", "freertos", "embedded linux", "can bus"],
                "soft_skills": ["concurrency reasoning", "systematic testing", "clear documentation"],
                "tools": ["FreeRTOS", "Raspberry Pi", "Yocto or Buildroot"],
                "learning_resources": ["Mastering the FreeRTOS Real Time Kernel", "Bootlin embedded Linux slides"],
                "certifications": ["FreeRTOS tutorial completion"],
                "projects": ["Build a multi-task data logger on FreeRTOS with a UART console and watchdog recovery"],
                "salary_india": "INR 5.5-9.0 LPA",
            },
            {
                "title": "PCB Design and Board Bring-up",
                "time_estimate": "2 months",
                "timeline": "Month 8-9",
                "objective": "Design a board that can be manufactured, then find out what you got wrong when it comes back.",
                "technical_skills": ["pcb design", "kicad", "schematic capture", "emc/emi", "hardware debugging"],
                "soft_skills": ["attention to detail", "cost awareness", "documentation"],
                "tools": ["KiCad", "Altium Designer (student)", "Oscilloscope", "Bench supply"],
                "learning_resources": ["KiCad like a Pro", "IPC-2221 design basics"],
                "certifications": ["KiCad certification (optional)"],
                "projects": ["Design a 2-layer sensor node board, get it fabricated and bring it up to first working firmware"],
                "salary_india": "INR 6.0-10.0 LPA",
            },
            {
                "title": "Connected Product Portfolio",
                "time_estimate": "2 months",
                "timeline": "Month 10-11",
                "objective": "Ship an end-to-end device: firmware, wireless link, backend and a dashboard, with logs that explain failures.",
                "technical_skills": ["iot protocols", "mqtt", "bluetooth low energy", "sensors", "python"],
                "soft_skills": ["product thinking", "written walkthroughs", "reliability habits"],
                "tools": ["ESP32", "MQTT broker", "Grafana", "Git"],
                "learning_resources": ["MQTT essentials", "ESP-IDF getting started"],
                "certifications": ["AWS IoT or Azure IoT fundamentals (free tier)"],
                "projects": ["Publish an IoT node that survives a power cycle, publishes to a dashboard and reports its own health"],
                "salary_india": "INR 7.0-12.0 LPA",
            },
        ],
        "target_template": {
            "title": "Embedded Engineer",
            "time_estimate": "1 month",
            "timeline": "Final month",
            "objective": "Show a working device you built end to end, and defend every design choice in it.",
            "technical_skills": ["embedded c", "rtos", "pcb design", "hardware debugging", "iot protocols"],
            "soft_skills": ["debugging patience", "cost awareness", "documentation"],
            "tools": ["Oscilloscope", "Logic analyzer", "KiCad", "Git"],
            "learning_resources": ["Embedded interview question banks", "Hardware bring-up postmortems"],
            "certifications": ["FreeRTOS or STM32 certification"],
            "projects": ["One board plus firmware plus dashboard, documented from schematic to logs"],
            "salary_india": "INR 7.0-12.0 LPA",
        },
    },
    "telecom": {
        "starter_skills": ["signal processing", "matlab", "networking", "python", "linux"],
        "total_time": "8-11 months",
        "route_options": [
            {
                "title": "RF and antenna route",
                "duration": "9-11 months",
                "description": "Impedance, matching and radiation first, then simulation and measurement of a real antenna.",
                "recommended": True,
            },
            {
                "title": "Signal processing route",
                "duration": "8-10 months",
                "description": "DSP maths and implementation: filters, modulation, estimation, then a working software radio link.",
                "recommended": False,
            },
            {
                "title": "Telecom network route",
                "duration": "8-10 months",
                "description": "Access, transport and core networks, protocol traces and the operational side of a live network.",
                "recommended": False,
            },
        ],
        "steps": [
            {
                "title": "Signals and Systems Refresher",
                "time_estimate": "2 months",
                "timeline": "Month 1-2",
                "objective": "Get comfortable with sampling, Fourier, filters and noise, and implement each one in code rather than only on paper.",
                "technical_skills": ["signal processing", "matlab", "python"],
                "soft_skills": ["mathematical honesty", "plotting discipline", "patience"],
                "tools": ["MATLAB or Octave", "Python with numpy and scipy"],
                "learning_resources": ["Oppenheim signals and systems lectures", "Think DSP by Allen Downey"],
                "certifications": ["MATLAB Onramp"],
                "projects": ["Implement FFT filtering and plot a BER curve for a QPSK link in Python"],
                "salary_india": "INR 2.5-4.5 LPA",
            },
            {
                "title": "Digital Communication",
                "time_estimate": "2-3 months",
                "timeline": "Month 3-4",
                "objective": "Build a working digital link end to end: modulate, transmit, add noise, demodulate and measure what you lost.",
                "technical_skills": ["wireless communication", "dsp", "simulink", "lte", "5g"],
                "soft_skills": ["experiment design", "clear reporting", "debugging"],
                "tools": ["GNU Radio", "Simulink", "RTL-SDR dongle"],
                "learning_resources": ["GNU Radio tutorials", "Sklar digital communications chapters 1-5"],
                "certifications": ["GNU Radio academy"],
                "projects": ["Build a QPSK transmitter and receiver in GNU Radio and measure EVM and BER against theory"],
                "salary_india": "INR 4.0-7.0 LPA",
            },
            {
                "title": "RF, Antenna and Link Budget",
                "time_estimate": "3 months",
                "timeline": "Month 5-7",
                "objective": "Design an antenna that meets a spec, simulate it, then measure it and explain the difference.",
                "technical_skills": ["rf design", "antenna design", "link budget", "hfss", "ansys"],
                "soft_skills": ["spec discipline", "measurement care", "documentation"],
                "tools": ["HFSS or CST (student)", "Vector network analyzer", "Smith chart tools"],
                "learning_resources": ["Antenna Theory by Balanis, chapters 1-4", "Microwave Engineering basics"],
                "certifications": ["Ansys student certification"],
                "projects": ["Design and simulate a 2.4 GHz patch antenna and compute the full link budget for a 100 m link"],
                "salary_india": "INR 5.5-9.5 LPA",
            },
            {
                "title": "Networks and Telecom Systems",
                "time_estimate": "2-3 months",
                "timeline": "Month 8-9",
                "objective": "Follow a call from the handset to the core: what each interface carries and how to prove it from a trace.",
                "technical_skills": ["telecom networks", "network protocols", "tcp/ip", "optical networks", "linux"],
                "soft_skills": ["systems thinking", "trace reading", "incident writing"],
                "tools": ["Wireshark", "Cisco Packet Tracer", "Linux networking tools"],
                "learning_resources": ["5G NR in bullets", "Computer Networking: a Top-Down Approach, transport chapters"],
                "certifications": ["Cisco CCNA or Nokia associate track"],
                "projects": ["Trace and document one call flow across an LTE or 5G core lab setup, interface by interface"],
                "salary_india": "INR 5.0-8.5 LPA",
            },
            {
                "title": "Specialise and Certify",
                "time_estimate": "1-2 months",
                "timeline": "Month 10-11",
                "objective": "Pick the sub-field you want to be hired for and produce one artefact that proves it.",
                "technical_skills": ["satellite communication", "optical networks", "python", "documentation"],
                "soft_skills": ["focus", "interview storytelling", "peer review"],
                "tools": ["Python notebooks", "Git", "Markdown portfolio"],
                "learning_resources": ["Satellite communications primer", "Optical fibre link design notes"],
                "certifications": ["Nokia or Ericsson associate certification"],
                "projects": ["Publish a link-budget calculator plus one measured antenna or link result with method notes"],
                "salary_india": "INR 7.0-12.0 LPA",
            },
        ],
        "target_template": {
            "title": "Telecom Engineer",
            "time_estimate": "1 month",
            "timeline": "Final month",
            "objective": "Prove one measured result in RF, DSP or networks, and explain the theory behind the numbers.",
            "technical_skills": ["rf design", "signal processing", "telecom networks", "link budget", "python"],
            "soft_skills": ["measurement discipline", "clear reporting", "focus"],
            "tools": ["GNU Radio", "HFSS or CST", "Wireshark", "VNA"],
            "learning_resources": ["RF and telecom interview question banks", "Link budget worked examples"],
            "certifications": ["Nokia, Ericsson or Cisco associate track"],
            "projects": ["A measured antenna or link result plus the calculator that predicted it"],
            "salary_india": "INR 7.0-12.0 LPA",
        },
    },
    "semiconductor_fab": {
        "starter_skills": ["device physics", "electronics", "semiconductor fabrication", "python", "statistics"],
        "total_time": "8-11 months",
        "route_options": [
            {
                "title": "Process integration route",
                "duration": "9-11 months",
                "description": "Own a flow: each process step, its window and how steps interact across a lot.",
                "recommended": True,
            },
            {
                "title": "Yield and defect engineering route",
                "duration": "8-10 months",
                "description": "Data-led: wafer maps, defect signatures, excursion response and yield learning.",
                "recommended": False,
            },
            {
                "title": "Packaging and test route",
                "duration": "8-10 months",
                "description": "Assembly, reliability and test programme design for parts leaving the fab.",
                "recommended": False,
            },
        ],
        "steps": [
            {
                "title": "Semiconductor Device Physics",
                "time_estimate": "2 months",
                "timeline": "Month 1-2",
                "objective": "Explain how a MOSFET turns on, where the leakage comes from, and what scaling does to both.",
                "technical_skills": ["device physics", "electronics", "cmos"],
                "soft_skills": ["physical intuition", "careful reading", "note keeping"],
                "tools": ["Python", "Jupyter"],
                "learning_resources": ["Semiconductor Device Fundamentals by Pierret, chapters 1-5", "MOSFET IV curve notebooks"],
                "certifications": ["Semiconductor 101 (SIA) module 1"],
                "projects": ["Model a MOSFET IV curve in Python and compare it with a real datasheet"],
                "salary_india": "INR 3.0-5.0 LPA",
            },
            {
                "title": "Wafer Fabrication Process Steps",
                "time_estimate": "2-3 months",
                "timeline": "Month 3-5",
                "objective": "Write a process flow from bare wafer to functional device, and name the failure mode of each step.",
                "technical_skills": ["semiconductor fabrication", "wafer processing", "cleanroom processes", "cmos"],
                "soft_skills": ["process discipline", "safety awareness", "documentation"],
                "tools": ["Process flow templates", "Virtual fab simulators"],
                "learning_resources": ["Silicon Run video series", "Cleanroom protocol primers"],
                "certifications": ["Semiconductor 101 (SIA) module 2"],
                "projects": ["Write a 4-mask NMOS process flow and list the failure modes and controls for each step"],
                "salary_india": "INR 4.5-7.5 LPA",
            },
            {
                "title": "Metrology, Yield and Defect Analysis",
                "time_estimate": "2-3 months",
                "timeline": "Month 6-7",
                "objective": "Turn wafer data into a ranked list of causes instead of a chart nobody acts on.",
                "technical_skills": ["yield analysis", "data analysis", "python", "statistics"],
                "soft_skills": ["statistical honesty", "clear writing", "prioritisation"],
                "tools": ["Python with pandas", "JMP or R", "Wafer map tooling"],
                "learning_resources": ["Statistical process control basics", "Yield learning case studies"],
                "certifications": ["Six Sigma yellow belt"],
                "projects": ["Analyse a public wafer-map dataset and rank the top three defect signatures with evidence"],
                "salary_india": "INR 5.5-9.0 LPA",
            },
            {
                "title": "Package, Test and Reliability",
                "time_estimate": "2 months",
                "timeline": "Month 8-9",
                "objective": "Understand what happens after the fab: assembly, qualification and the test programme that proves a part.",
                "technical_skills": ["dft", "hardware debugging", "yield analysis"],
                "soft_skills": ["reliability mindset", "test planning", "report writing"],
                "tools": ["ATE basics", "Burn-in and ESD test references"],
                "learning_resources": ["Packaging fundamentals", "JEDEC qualification standards overview"],
                "certifications": ["JEDEC standards primer"],
                "projects": ["Build a test plan for a packaged part including burn-in, ESD and temperature checks"],
                "salary_india": "INR 6.0-10.0 LPA",
            },
            {
                "title": "Fab Readiness Portfolio",
                "time_estimate": "1-2 months",
                "timeline": "Month 10-11",
                "objective": "Present process, yield and test work as one story an interviewer can follow in ten minutes.",
                "technical_skills": ["documentation", "data analysis", "python"],
                "soft_skills": ["interview storytelling", "visual explanation", "focus"],
                "tools": ["Markdown portfolio", "Git"],
                "learning_resources": ["Semiconductor career path interviews", "Process integration case studies"],
                "certifications": ["Semiconductor 101 (SIA) full certificate"],
                "projects": ["Publish the process flow, yield analysis and test plan together as one portfolio"],
                "salary_india": "INR 7.0-12.0 LPA",
            },
        ],
        "target_template": {
            "title": "Semiconductor Process Engineer",
            "time_estimate": "1 month",
            "timeline": "Final month",
            "objective": "Present a process, yield or test problem the way a fab team would: data, cause, control, result.",
            "technical_skills": ["semiconductor fabrication", "yield analysis", "statistics", "device physics"],
            "soft_skills": ["statistical honesty", "prioritisation", "report writing"],
            "tools": ["Python with pandas", "JMP or R", "Wafer map tooling"],
            "learning_resources": ["Yield learning case studies", "Process integration interview notes"],
            "certifications": ["Semiconductor 101 (SIA) certificate"],
            "projects": ["One fab portfolio: process flow, yield analysis and test plan together"],
            "salary_india": "INR 7.0-12.0 LPA",
        },
    },
})


FAMILY_BLUEPRINTS.update({
    "electrical": {
        "starter_skills": ["electrical design", "circuit design", "matlab", "autocad", "power systems"],
        "total_time": "8-11 months",
        "route_options": [
            {
                "title": "Power systems and grid route",
                "duration": "9-11 months",
                "description": "Load flow, protection and switchgear first, the route most Indian utilities and EPC firms hire for.",
                "recommended": True,
            },
            {
                "title": "Control and automation route",
                "duration": "8-10 months",
                "description": "PLC, SCADA and instrumentation, for plants and automation integrators.",
                "recommended": False,
            },
            {
                "title": "Renewables and EV route",
                "duration": "8-10 months",
                "description": "Solar, storage and EV powertrains, the fastest-growing hiring area in the sector.",
                "recommended": False,
            },
        ],
        "steps": [
            {
                "title": "Electrical Fundamentals and CAD",
                "time_estimate": "2 months",
                "timeline": "Month 1-2",
                "objective": "Read a single-line diagram, size a cable and draw the panel schedule yourself.",
                "technical_skills": ["electrical design", "circuit design", "autocad", "autocad electrical"],
                "soft_skills": ["precision", "safety awareness", "documentation"],
                "tools": ["AutoCAD Electrical", "Multimeter", "Clamp meter"],
                "learning_resources": ["Electrical design drawing standards", "AutoCAD Electrical tutorials"],
                "certifications": ["AutoCAD Electrical fundamentals"],
                "projects": ["Draw a single-line diagram and panel schedule for a small building, with cable sizing shown"],
                "salary_india": "INR 2.5-4.5 LPA",
            },
            {
                "title": "Power Systems Analysis",
                "time_estimate": "2-3 months",
                "timeline": "Month 3-5",
                "objective": "Run load flow and fault studies and explain why a network behaves the way it does.",
                "technical_skills": ["power systems", "load flow analysis", "fault analysis", "etap"],
                "soft_skills": ["modelling discipline", "assumption logging", "clear reporting"],
                "tools": ["ETAP", "MATLAB", "Python"],
                "learning_resources": ["Power system analysis lectures", "ETAP getting started guides"],
                "certifications": ["ETAP or PSS/E basics certificate"],
                "projects": ["Run load flow and fault analysis on a 5-bus network and justify every setting you chose"],
                "salary_india": "INR 4.0-6.5 LPA",
            },
            {
                "title": "Protection, Switchgear and Standards",
                "time_estimate": "2-3 months",
                "timeline": "Month 6-7",
                "objective": "Coordinate relays so the right breaker trips first, and cite the standard behind each choice.",
                "technical_skills": ["switchgear", "protection coordination", "relay coordination", "ieee standards", "cable sizing"],
                "soft_skills": ["standard literacy", "careful review", "written justification"],
                "tools": ["ETAP protection module", "Relay test sets (lab)"],
                "learning_resources": ["IEEE 242 protection basics", "Switchgear selection guides"],
                "certifications": ["Protection and switchgear short course"],
                "projects": ["Produce a protection coordination study for a distribution feeder with time-current curves"],
                "salary_india": "INR 5.0-8.0 LPA",
            },
            {
                "title": "Control, Automation and SCADA",
                "time_estimate": "2 months",
                "timeline": "Month 8-9",
                "objective": "Automate a real sequence and make it observable, so a plant engineer can trust it.",
                "technical_skills": ["control systems", "pid control", "plc", "scada", "instrumentation"],
                "soft_skills": ["system thinking", "commissioning discipline", "troubleshooting"],
                "tools": ["Siemens TIA Portal or Allen-Bradley (student)", "SCADA simulator", "MATLAB Simulink"],
                "learning_resources": ["PLC programming basics", "PID tuning worked examples"],
                "certifications": ["Siemens or Rockwell PLC certificate"],
                "projects": ["Automate a motor start sequence on a PLC, tune the loop and log it in SCADA"],
                "salary_india": "INR 5.5-9.0 LPA",
            },
            {
                "title": "Renewables, EV and Interview Readiness",
                "time_estimate": "2 months",
                "timeline": "Month 10-11",
                "objective": "Size a solar plant or an EV pack and defend the numbers commercially, not just technically.",
                "technical_skills": ["solar pv", "pv system design", "battery storage", "ev powertrain", "grid interconnection"],
                "soft_skills": ["commercial awareness", "presentation", "trade-off reasoning"],
                "tools": ["PVsyst", "PVWatts", "Excel models"],
                "learning_resources": ["MNRE solar rooftop guidelines", "EV powertrain primers"],
                "certifications": ["Solar rooftop installer or PVsyst certificate"],
                "projects": ["Size a rooftop solar plant with yield, payback and interconnection notes, then present it"],
                "salary_india": "INR 7.0-12.0 LPA",
            },
        ],
        "target_template": {
            "title": "Electrical Engineer",
            "time_estimate": "1 month",
            "timeline": "Final month",
            "objective": "Present one design, one study and one automation project the way an interview panel will probe them.",
            "technical_skills": ["power systems", "protection coordination", "plc", "solar pv", "etap"],
            "soft_skills": ["safety mindset", "clear explanation", "ownership"],
            "tools": ["ETAP", "AutoCAD Electrical", "MATLAB"],
            "learning_resources": ["Electrical interview question banks", "Protection case studies"],
            "certifications": ["ETAP or Siemens automation track"],
            "projects": ["One portfolio: single-line diagram, coordination study and a working PLC sequence"],
            "salary_india": "INR 7.0-12.0 LPA",
        },
    },
    "mechanical": {
        "starter_skills": ["mechanical design", "solidworks", "manufacturing processes", "thermodynamics", "matlab"],
        "total_time": "8-11 months",
        "route_options": [
            {
                "title": "Design and CAD route",
                "duration": "8-10 months",
                "description": "Modelling, GD&T and design for manufacturing, the route core design teams hire from.",
                "recommended": True,
            },
            {
                "title": "Manufacturing and production route",
                "duration": "8-10 months",
                "description": "Process, quality and line improvement, for plants and production teams.",
                "recommended": False,
            },
            {
                "title": "Thermal and automotive route",
                "duration": "9-11 months",
                "description": "Heat transfer, CFD or vehicle systems, for automotive and HVAC employers.",
                "recommended": False,
            },
        ],
        "steps": [
            {
                "title": "Engineering Drawing and CAD",
                "time_estimate": "2 months",
                "timeline": "Month 1-2",
                "objective": "Model a real assembly and produce drawings a machinist could actually build from.",
                "technical_skills": ["mechanical design", "solidworks", "3d modeling", "gd&t"],
                "soft_skills": ["spatial reasoning", "precision", "documentation"],
                "tools": ["SolidWorks", "AutoCAD", "3D printer"],
                "learning_resources": ["Engineering drawing standards", "SolidWorks essentials"],
                "certifications": ["CSWA or SolidWorks associate"],
                "projects": ["Model a 20-part assembly with drawings and GD&T callouts, then 3D print one part"],
                "salary_india": "INR 2.5-4.5 LPA",
            },
            {
                "title": "Design for Manufacturing",
                "time_estimate": "2-3 months",
                "timeline": "Month 3-4",
                "objective": "Cut cost and failure out of a design before it is ever made.",
                "technical_skills": ["dfm", "tolerance analysis", "material selection", "bill of materials", "fea"],
                "soft_skills": ["cost awareness", "structured review", "clear reporting"],
                "tools": ["SolidWorks Simulation", "ANSYS", "Excel stack-ups"],
                "learning_resources": ["DFM guidelines", "Tolerance stack-up worked examples"],
                "certifications": ["GD&T fundamentals certificate"],
                "projects": ["Redesign a bracket for machining cost and prove the change with a tolerance stack-up"],
                "salary_india": "INR 4.0-6.5 LPA",
            },
            {
                "title": "Manufacturing and Quality",
                "time_estimate": "2-3 months",
                "timeline": "Month 5-6",
                "objective": "Measure a process, find the constraint and improve it with evidence.",
                "technical_skills": ["manufacturing processes", "lean manufacturing", "six sigma", "statistical process control", "line balancing"],
                "soft_skills": ["data discipline", "shop-floor communication", "prioritisation"],
                "tools": ["Minitab or Excel", "Stopwatch time study", "ERP basics"],
                "learning_resources": ["Lean manufacturing primers", "Six Sigma green belt material"],
                "certifications": ["Six Sigma green belt"],
                "projects": ["Run a time study and rebalance a line to cut cycle time, showing before and after"],
                "salary_india": "INR 5.0-8.0 LPA",
            },
            {
                "title": "Thermal and Fluid Analysis",
                "time_estimate": "2 months",
                "timeline": "Month 7-8",
                "objective": "Predict temperatures before you build, then check the prediction against a measurement.",
                "technical_skills": ["thermal engineering", "heat transfer", "cfd", "ansys fluent", "heat exchangers"],
                "soft_skills": ["modelling honesty", "validation habits", "documentation"],
                "tools": ["ANSYS Fluent", "SolidWorks Flow Simulation", "Thermocouples"],
                "learning_resources": ["Heat transfer refresher", "ANSYS Fluent tutorials"],
                "certifications": ["ANSYS student certification"],
                "projects": ["Simulate a heat sink in ANSYS Fluent and check it against a hand calculation"],
                "salary_india": "INR 5.5-9.0 LPA",
            },
            {
                "title": "Automotive or HVAC Specialisation",
                "time_estimate": "2 months",
                "timeline": "Month 9-10",
                "objective": "Pick the industry you want and own one system inside it.",
                "technical_skills": ["ic engines", "vehicle dynamics", "hvac design", "heat load calculation", "ashrae standards"],
                "soft_skills": ["focus", "system thinking", "client communication"],
                "tools": ["CATIA", "Revit", "HVAC load software"],
                "learning_resources": ["Automotive systems primer", "ASHRAE fundamentals"],
                "certifications": ["HVAC design or automotive systems certificate"],
                "projects": ["Do a full HVAC heat load calculation for a 2000 sq ft office, or a vehicle dynamics study"],
                "salary_india": "INR 7.0-12.0 LPA",
            },
        ],
        "target_template": {
            "title": "Mechanical Engineer",
            "time_estimate": "1 month",
            "timeline": "Final month",
            "objective": "Walk an interviewer through one design, one process improvement and one analysis you validated.",
            "technical_skills": ["mechanical design", "dfm", "manufacturing processes", "cfd", "hvac design"],
            "soft_skills": ["cost awareness", "clear explanation", "ownership"],
            "tools": ["SolidWorks", "ANSYS", "Minitab"],
            "learning_resources": ["Mechanical interview question banks", "Design case studies"],
            "certifications": ["SolidWorks or ANSYS certification track"],
            "projects": ["One portfolio: assembly with drawings, a costed redesign and a validated analysis"],
            "salary_india": "INR 7.0-12.0 LPA",
        },
    },
    "civil": {
        "starter_skills": ["surveying", "autocad", "rcc", "estimation", "construction management"],
        "total_time": "8-11 months",
        "route_options": [
            {
                "title": "Site execution route",
                "duration": "8-10 months",
                "description": "Drawings, quality and coordination on site, the route most civil graduates start on.",
                "recommended": True,
            },
            {
                "title": "Structural design route",
                "duration": "9-11 months",
                "description": "Analysis and design to IS codes, for design consultancies.",
                "recommended": False,
            },
            {
                "title": "Quantity surveying and cost route",
                "duration": "8-10 months",
                "description": "BOQ, rate analysis and contracts, for consultancies and contractor commercial teams.",
                "recommended": False,
            },
        ],
        "steps": [
            {
                "title": "Construction Basics and Drawing Reading",
                "time_estimate": "2 months",
                "timeline": "Month 1-2",
                "objective": "Read a drawing set and turn it into quantities and a bar bending schedule.",
                "technical_skills": ["construction management", "rcc", "concrete technology", "autocad", "surveying"],
                "soft_skills": ["attention to detail", "site safety", "note keeping"],
                "tools": ["AutoCAD", "Total station", "Excel"],
                "learning_resources": ["IS 456 basics", "Bar bending schedule worked examples"],
                "certifications": ["AutoCAD civil certificate"],
                "projects": ["Read a G+2 drawing set and produce a bar bending schedule with quantities"],
                "salary_india": "INR 2.5-4.5 LPA",
            },
            {
                "title": "Site Execution and Quality",
                "time_estimate": "2-3 months",
                "timeline": "Month 3-5",
                "objective": "Run a slab pour the way it should be run, with the checks written down.",
                "technical_skills": ["site execution", "quality control", "safety procedures", "vendor coordination", "project scheduling"],
                "soft_skills": ["coordination", "firmness on quality", "clear reporting"],
                "tools": ["MS Project or Primavera (student)", "Slump cone test kit", "Checklists"],
                "learning_resources": ["Method statement templates", "Concrete quality control basics"],
                "certifications": ["NEBOSH or construction safety basics"],
                "projects": ["Write a method statement and inspection plan for an RCC slab, then track one pour"],
                "salary_india": "INR 4.0-6.5 LPA",
            },
            {
                "title": "Structural Analysis and Design",
                "time_estimate": "2-3 months",
                "timeline": "Month 6-7",
                "objective": "Design a frame that satisfies the code, and show the checks that prove it.",
                "technical_skills": ["structural design", "staad pro", "load calculations", "rcc design", "is codes"],
                "soft_skills": ["code literacy", "conservative judgement", "documentation"],
                "tools": ["STAAD Pro", "ETABS", "Excel design sheets"],
                "learning_resources": ["IS 456 and IS 800 essentials", "STAAD Pro tutorials"],
                "certifications": ["STAAD Pro or ETABS training certificate"],
                "projects": ["Model and design a G+3 frame in STAAD Pro and show every IS 456 check"],
                "salary_india": "INR 5.0-8.0 LPA",
            },
            {
                "title": "Estimation, Tendering and Contracts",
                "time_estimate": "2 months",
                "timeline": "Month 8-9",
                "objective": "Price work properly: quantities, rates, and the contract clauses that decide who pays.",
                "technical_skills": ["quantity surveying", "boq preparation", "rate analysis", "tendering", "contract management"],
                "soft_skills": ["commercial awareness", "negotiation", "accuracy"],
                "tools": ["Excel", "Costing software", "AutoCAD take-offs"],
                "learning_resources": ["CPWD rate analysis patterns", "Contract clause primers"],
                "certifications": ["Quantity surveying short course"],
                "projects": ["Prepare a BOQ with rate analysis for a small building and defend the rates"],
                "salary_india": "INR 5.0-8.0 LPA",
            },
            {
                "title": "Specialise: transport or water",
                "time_estimate": "2 months",
                "timeline": "Month 10-11",
                "objective": "Pick the sub-discipline you want and produce one design an interviewer can question.",
                "technical_skills": ["highway design", "pavement design", "irc codes", "hydrology", "epanet", "storm water design"],
                "soft_skills": ["focus", "public-safety thinking", "presentation"],
                "tools": ["MX Road", "EPANET", "QGIS"],
                "learning_resources": ["IRC code summaries", "Storm water design guides"],
                "certifications": ["Highway or water resources design certificate"],
                "projects": ["Design a storm water drainage network for a layout, or a pavement section to IRC"],
                "salary_india": "INR 7.0-12.0 LPA",
            },
        ],
        "target_template": {
            "title": "Civil Engineer",
            "time_estimate": "1 month",
            "timeline": "Final month",
            "objective": "Present one executed site, one design and one costed BOQ, and answer the questions a site engineer gets.",
            "technical_skills": ["site execution", "structural design", "quantity surveying", "is codes", "autocad"],
            "soft_skills": ["site discipline", "clear explanation", "ownership"],
            "tools": ["STAAD Pro", "AutoCAD", "Excel"],
            "learning_resources": ["Civil interview question banks", "Site execution case studies"],
            "certifications": ["STAAD Pro or quantity surveying certification"],
            "projects": ["One portfolio: site report, designed frame and a costed BOQ"],
            "salary_india": "INR 7.0-12.0 LPA",
        },
    },
})


FAMILY_KEYWORDS = [
    # Electronics & Communication (added 2026-12-17). First, so VLSI, embedded and
    # telecom roles reach their own blueprints before the generic groups match.
    ("semiconductor_fab", ["semiconductor process", "semiconductor fabrication", "fabrication engineer", "wafer", "cleanroom", "process integration", "device physics", "yield engineer"]),
    ("vlsi", ["vlsi", "physical design", "design verification", "verification engineer", "dft engineer", "scan insertion", "analog design", "mixed-signal", "asic design", "asic engineer", "asic verification", "fpga", "semiconductor"]),
    ("embedded_hardware", ["embedded", "firmware", "rtos", "microcontroller", "pcb", "hardware engineer", "iot engineer", "iot developer", "automotive electronics", "automotive ecu", "ecu engineer", "robotics", "automation engineer", "power electronics", "mechatronics", "drone", "uav"]),
    ("electrical", ["electrical", "power systems", "substation", "switchgear", "solar", "renewable", "battery engineer", "powertrain", "control systems engineer", "maintenance engineer", "transmission line"]),
    ("mechanical", ["mechanical", "cad/cam", "manufacturing", "production engineer", "thermal engineer", "automobile", "automotive engineer", "hvac"]),
    ("civil", ["civil", "site engineer", "structural", "quantity surveyor", "transportation engineer", "water resources", "highway", "construction engineer"]),
    ("telecom", ["telecom", "rf engineer", "antenna", "signal processing", "dsp engineer", "satellite", "wireless", "network engineer", "optical network", "5g"]),
    # Added 2026-12-17. Ordered before the original groups so the new roles reach
    # their own blueprints; the original groups keep their exact order below.
    ("ai_ml", ["machine learning", "ai engineer", "ml engineer", "artificial intelligence", "deep learning", "data scientist", "mlops", "genai", "generative ai", "llm engineer", "prompt engineer", "prompt engineering"]),
    ("security", ["cyber", "security", "infosec", "penetration test", "soc analyst"]),
    ("qa", ["qa engineer", "qa analyst", "qa tester", "quality assurance", "test engineer", "testing", "sdet", "automation test"]),
    ("mobile", ["mobile", "android", "ios developer", "flutter", "react native", "app developer"]),
    ("data_engineering", ["data engineer", "etl", "data pipeline", "warehouse", "spark", "airflow"]),
    ("cloud", ["cloud", "devops", "sre", "site reliability", "platform engineer", "infrastructure", "mlops engineer"]),
    ("systems", ["systems engineer", "system engineer", "embedded", "firmware", "rtos"]),
    ("product_support", ["product support", "technical support", "support engineer", "support", "crm", "helpdesk", "customer success"]),
    ("full_stack", ["full stack", "fullstack"]),
    ("frontend", ["frontend", "front end", "ui developer", "react", "web developer"]),
    ("backend", ["backend", "back end", "api", "server", "python developer"]),
    ("data", ["data", "analytics", "analyst", "bi", "business intelligence", "scientist"]),
    ("marketing", ["marketing", "seo", "content", "growth", "digital marketing"]),
    ("finance", ["finance", "financial", "accounts", "accounting", "fp&a"]),
]


_DISPLAY_ACRONYMS = {
    "vlsi": "VLSI",
    "dft": "DFT",
    "rf": "RF",
    "dsp": "DSP",
    "pcb": "PCB",
    "iot": "IoT",
    "ecu": "ECU",
    "asic": "ASIC",
    "ai": "AI",
    "ml": "ML",
    "api": "API",
    "qa": "QA",
    "ui": "UI",
    "ux": "UX",
    "sre": "SRE",
    "ios": "iOS",
    "ev": "EV",
    "uav": "UAV",
    "hvac": "HVAC",
    "llm": "LLM",
    "mlops": "MLOps",
    "genai": "GenAI",
    "cad": "CAD",
    "cam": "CAM",
    "plc": "PLC",
    "scada": "SCADA",
    "bms": "BMS",
    "cng": "CNG",
}


def _display_title(value: str) -> str:
    """Title-case a role name without wrecking the acronyms in it."""
    parts = re.split(r"([\s/&-]+)", (value or "").strip().title())
    return "".join(_DISPLAY_ACRONYMS.get(part.strip().lower(), part) for part in parts)

def _unique(items: list[str], limit: int | None = None) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for item in items:
        clean = str(item or "").strip()
        if not clean:
            continue
        key = clean.lower()
        if key in seen:
            continue
        seen.add(key)
        result.append(clean)
        if limit and len(result) >= limit:
            break
    return result


def _detect_family(target_role: str, domain: str) -> str:
    haystack = f"{target_role} {domain}".lower()
    for family, keywords in FAMILY_KEYWORDS:
        if any(keyword in haystack for keyword in keywords):
            return family
    return "generic"


def _starter_skills(target_role: str, domain: str = "") -> list[str]:
    family = _detect_family(target_role, domain)
    return FAMILY_BLUEPRINTS.get(family, FAMILY_BLUEPRINTS["generic"])["starter_skills"]


def _slugify_course_id(value: str) -> str:
    normalized = re.sub(r"[^a-z0-9]+", "_", value.strip().lower()).strip("_")
    return normalized or "roadmap_resource"


def _course_reference(course_id: str, title: str | None = None) -> dict[str, str]:
    reference = {"course_id": course_id}
    if title:
        reference["title"] = title
    return reference


def _course_reference_from_title(title: str) -> dict[str, str]:
    clean = str(title or "").strip()
    mapped_course_id = LEGACY_TITLE_TO_COURSE_ID.get(clean.lower())
    course_id = mapped_course_id or _slugify_course_id(clean)
    resolved_title = COURSE_TITLE_BY_ID.get(course_id, clean)
    return _course_reference(course_id, resolved_title)


def _course_for_skill(skill: str) -> dict[str, str]:
    clean = str(skill or "").strip()
    if not clean:
        return _course_reference("roadmap_resource", "Guided course")

    course_id = COURSE_ID_BY_SKILL.get(clean.lower())
    if course_id:
        return _course_reference(course_id, COURSE_TITLE_BY_ID[course_id])

    return _course_reference_from_title(f"{clean.title()} guided course")


def _roadmap_item_key(item: Any) -> str:
    if isinstance(item, dict):
        course_id = str(item.get("course_id") or "").strip().lower()
        if course_id:
            return f"course:{course_id}"
        title = str(item.get("title") or "").strip().lower()
        if title:
            return f"title:{title}"
    return f"text:{str(item or '').strip().lower()}"


def _unique_roadmap_items(items: list[Any], limit: int | None = None) -> list[Any]:
    seen: set[str] = set()
    result: list[Any] = []
    for item in items:
        if isinstance(item, str):
            clean = item.strip()
            if not clean:
                continue
            normalized_item: Any = _course_reference_from_title(clean)
        else:
            normalized_item = item

        key = _roadmap_item_key(normalized_item)
        if key in seen:
            continue
        seen.add(key)
        result.append(normalized_item)
        if limit and len(result) >= limit:
            break
    return result


def _salary_region(location: str) -> str:
    location_lower = (location or "").strip().lower()
    india_markers = {
        "india",
        "remote",
        "bangalore",
        "bengaluru",
        "hyderabad",
        "chennai",
        "mumbai",
        "pune",
        "delhi",
        "gurgaon",
        "noida",
        "kolkata",
        "ahmedabad",
        "kochi",
    }
    if not location_lower or any(marker in location_lower for marker in india_markers):
        return "India"
    return "Your market"


def _salary_text(step: dict[str, Any], region: str) -> str:
    if region == "India":
        return step.get("salary_india", "INR 4.0-7.0 LPA")
    return step.get("salary_global", "Varies by location and company tier")


def _experience_snapshot(experience_level: str, years_of_experience: float, domain: str, current_skills: list[str]) -> tuple[str, str]:
    level = (experience_level or "student").lower()
    skills_line = ", ".join(current_skills[:3]) if current_skills else "foundational transferable skills"
    if level == "student":
        label = f"Student profile in {domain or 'your chosen domain'}"
        snapshot = f"You are starting from a student or learner profile and already have traction in {skills_line}."
    elif level == "fresher":
        label = f"Fresher in {domain or 'your domain'}"
        snapshot = f"You are in the early-career stage with roughly {years_of_experience or 0:.1f} years of experience and exposure to {skills_line}."
    elif level == "entry":
        label = f"Entry-level professional in {domain or 'your domain'}"
        snapshot = f"You already have entry-level experience and can use {skills_line} as the bridge into the next role."
    elif level in {"mid", "senior", "lead"}:
        label = f"{experience_level.title()} professional pivoting into {domain or 'your target domain'}"
        snapshot = f"You already bring real work experience, so this route focuses on closing domain-specific gaps around {skills_line}."
    else:
        label = f"Current profile in {domain or 'your domain'}"
        snapshot = f"You can build from your current strengths in {skills_line} and translate them into the target role."
    return label, snapshot


def _build_learning_stages(target_role: str, missing_skills: list[str], starter_skills: list[str]) -> list[dict[str, Any]]:
    skills = missing_skills[:6] or starter_skills
    beginner = skills[:2] or starter_skills[:2]
    intermediate = skills[2:4] or starter_skills[2:4]
    advanced = skills[4:6] or starter_skills[-2:]

    stages = []
    labels = [("Beginner", "0-30 days"), ("Intermediate", "31-60 days"), ("Advanced", "61-90 days")]
    milestone_lookup = {
        "Beginner": "Finish core fundamentals and build one guided mini-project.",
        "Intermediate": "Apply the new skills in a portfolio-ready project and prepare it for deployment.",
        "Advanced": "Deploy the project, document decisions clearly, and prepare interview walkthroughs.",
    }

    for (label, days), focus in zip(labels, [beginner, intermediate, advanced]):
        stages.append(
            {
                "stage": label,
                "days": days,
                "focus": focus,
                "courses": _unique_roadmap_items([_course_for_skill(skill) for skill in focus], limit=3),
                "milestone": milestone_lookup[label],
            }
        )
    return stages


def _derive_readiness_score(
    current_readiness_score: float | None,
    matched_skills: list[str],
    missing_skills: list[str],
    years_of_experience: float,
) -> tuple[float, float, str]:
    if current_readiness_score is None:
        current = 42 + (len(matched_skills[:6]) * 5) - (len(missing_skills[:6]) * 2) + min(years_of_experience, 4) * 4
    else:
        current = float(current_readiness_score)
    current = max(28.0, min(round(current, 1), 88.0))
    projected = max(current + 18, 76.0)
    projected += min(len(missing_skills[:5]) * 1.5, 8.0)
    projected = max(current + 6, min(round(projected, 1), 93.0))

    if projected >= 88:
        label = "Strong interview-ready trajectory"
    elif projected >= 80:
        label = "Good target-role readiness"
    else:
        label = "Needs focused execution, but realistic"
    return current, projected, label


def _build_route_steps(
    family_config: dict[str, Any],
    target_role: str,
    missing_skills: list[str],
    trending_skills: list[str],
    salary_region: str,
) -> list[dict[str, Any]]:
    dynamic_skills = _unique(missing_skills[:6] + trending_skills[:4] + family_config["starter_skills"], limit=8)
    source_steps = family_config["steps"] + [{"title": _display_title(target_role), **family_config["target_template"]}]

    built_steps: list[dict[str, Any]] = []
    for index, step in enumerate(source_steps, start=1):
        focus_window = dynamic_skills[max(0, index - 1): max(0, index - 1) + 2]
        technical_skills = _unique(step["technical_skills"] + focus_window + family_config["starter_skills"], limit=6)
        learning_resources = _unique_roadmap_items(step["learning_resources"] + [_course_for_skill(skill) for skill in technical_skills[:2]], limit=5)
        certifications = _unique_roadmap_items(step["certifications"] + [_course_for_skill(technical_skills[0])], limit=3)
        projects = _unique(step["projects"], limit=3)

        built_steps.append(
            {
                "step_number": index,
                "role_title": step["title"],
                "step_type": "target" if index == len(source_steps) else "transition",
                "time_estimate": step["time_estimate"],
                "cumulative_timeline": step["timeline"],
                "objective": step["objective"],
                "technical_skills": technical_skills,
                "soft_skills": _unique(step["soft_skills"], limit=4),
                "tools": _unique(step["tools"], limit=5),
                "learning_resources": learning_resources,
                "certifications": certifications,
                "projects": projects,
                "salary_range": _salary_text(step, salary_region),
            }
        )

    return built_steps


def generate_learning_roadmap(
    target_role: str,
    missing_skills: list[str],
    domain: str,
    mode: str,
    current_skills: list[str] | None = None,
    experience_level: str = "student",
    years_of_experience: float = 0.0,
    location: str = "",
    current_readiness_score: float | None = None,
    matched_skills: list[str] | None = None,
    trending_skills: list[str] | None = None,
) -> dict:
    target_role = (target_role or f"{domain} {mode}".strip()).strip()
    current_skills = current_skills or []
    matched_skills = matched_skills or []
    trending_skills = trending_skills or []

    family = _detect_family(target_role, domain)
    family_config = FAMILY_BLUEPRINTS.get(family, FAMILY_BLUEPRINTS["generic"])
    starter_skills = family_config["starter_skills"]
    salary_region = _salary_region(location)

    current_label, current_snapshot = _experience_snapshot(experience_level, years_of_experience, domain, current_skills)
    stages = _build_learning_stages(target_role, missing_skills, starter_skills)
    steps = _build_route_steps(family_config, target_role, missing_skills, trending_skills, salary_region)
    current_score, projected_score, readiness_label = _derive_readiness_score(
        current_readiness_score,
        matched_skills or current_skills,
        missing_skills,
        years_of_experience,
    )

    final_skills = _unique(
        [skill for step in steps for skill in step["technical_skills"][:3]] + matched_skills[:3] + trending_skills[:3],
        limit=10,
    )
    expected_salary_range = steps[-1]["salary_range"] if steps else "Varies by market"
    recommended_projects = _unique(
        [project for step in steps for project in step["projects"][:1]]
        + [
            f"Publish a visible portfolio proof aligned to {_display_title(target_role)} hiring expectations.",
            "Create a one-page transition story showing skills gained, projects shipped, and impact evidence.",
        ],
        limit=6,
    )

    readiness_summary = (
        f"You are currently around {round(current_score)}/100 for {_display_title(target_role)}-style opportunities. "
        f"If you complete the stepping-stone roles, projects, and the 90-day skill sprint, you can realistically move toward "
        f"{round(projected_score)}/100 readiness."
    )

    return {
        "target_role": _display_title(target_role),
        "summary": (
            f"This career path connects your current profile to {_display_title(target_role)} through realistic stepping-stone roles, "
            f"clear skill checkpoints, and a supporting 30/60/90-day learning sprint."
        ),
        "current_profile": {
            "label": current_label,
            "snapshot": current_snapshot,
            "experience_level": experience_level,
            "years_of_experience": years_of_experience,
            "strengths": _unique((matched_skills or current_skills or starter_skills)[:5], limit=5),
            "priority_gaps": _unique(missing_skills[:5] or starter_skills[:4], limit=5),
        },
        "route_options": family_config["route_options"],
        "steps": steps,
        "outcome": {
            "total_time_estimate": family_config["total_time"],
            "current_readiness_score": current_score,
            "projected_readiness_score": projected_score,
            "readiness_label": readiness_label,
            "readiness_summary": readiness_summary,
            "expected_salary_range": expected_salary_range,
            "salary_region": salary_region,
            "final_skills": final_skills,
        },
        "stages": stages,
        "recommended_projects": recommended_projects,
        "deployment_checklist": [
            "Add a clear README or case-study note for every major project milestone.",
            "Track each step with one visible proof artifact: dashboard, app, playbook, workflow, or slide deck.",
            "Refresh your resume and LinkedIn after every milestone role or project so recruiters see forward movement.",
            "Prepare two STAR stories and one technical walkthrough for each stepping-stone stage.",
            "Apply only after your portfolio proof, keywords, and interview stories match the target role language.",
        ],
    }
