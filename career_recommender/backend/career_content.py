"""Per-role learning content: skills, free courses and certificates.

Every course listed here is free to study (freeCodeCamp, Kaggle Learn, NPTEL,
Coursera audit, official documentation and vendor learning portals). Every URL
was checked for a 200 response before it was added; see tests/test_learning_content.py.

Certificates name the exact credential, the issuer and the official page. Some
of those credentials are paid exams, which is normal in engineering fields; the
course list stays free.
"""

from __future__ import annotations

import ml_ranker
import roadmap_generator as rg

COURSES = {
    # Software foundations
    "fcc_curriculum": {"name": "freeCodeCamp curriculum", "provider": "freeCodeCamp", "url": "https://www.freecodecamp.org/learn/"},
    "fcc_js": {"name": "JavaScript Algorithms and Data Structures", "provider": "freeCodeCamp", "url": "https://www.freecodecamp.org/learn/javascript-algorithms-and-data-structures/"},
    "fcc_backend": {"name": "Back End Development and APIs", "provider": "freeCodeCamp", "url": "https://www.freecodecamp.org/learn/back-end-development-and-apis/"},
    "fcc_frontend": {"name": "Front End Development Libraries", "provider": "freeCodeCamp", "url": "https://www.freecodecamp.org/learn/front-end-development-libraries/"},
    "fcc_python": {"name": "Scientific Computing with Python", "provider": "freeCodeCamp", "url": "https://www.freecodecamp.org/learn/scientific-computing-with-python/"},
    "fcc_database": {"name": "Relational Database", "provider": "freeCodeCamp", "url": "https://www.freecodecamp.org/learn/relational-database/"},
    "fcc_security": {"name": "Information Security", "provider": "freeCodeCamp", "url": "https://www.freecodecamp.org/learn/information-security/"},
    "fcc_data_analysis": {"name": "Data Analysis with Python", "provider": "freeCodeCamp", "url": "https://www.freecodecamp.org/learn/data-analysis-with-python/"},
    "fcc_ml": {"name": "Machine Learning with Python", "provider": "freeCodeCamp", "url": "https://www.freecodecamp.org/learn/machine-learning-with-python/"},
    "mdn_learn": {"name": "MDN web development learning path", "provider": "MDN Web Docs", "url": "https://developer.mozilla.org/en-US/docs/Learn"},
    "react_learn": {"name": "React learn", "provider": "React", "url": "https://react.dev/learn"},
    "py_tutorial": {"name": "The Python Tutorial", "provider": "Python Software Foundation", "url": "https://docs.python.org/3/tutorial/"},
    "fastapi_tutorial": {"name": "FastAPI tutorial", "provider": "FastAPI", "url": "https://fastapi.tiangolo.com/tutorial/"},
    "git_book": {"name": "Pro Git", "provider": "Git", "url": "https://git-scm.com/book/en/v2"},
    "postgres_tutorial": {"name": "PostgreSQL tutorial", "provider": "PostgreSQL", "url": "https://www.postgresql.org/docs/current/tutorial.html"},
    "docker_start": {"name": "Docker get started", "provider": "Docker", "url": "https://docs.docker.com/get-started/"},
    "k8s_tutorials": {"name": "Kubernetes tutorials", "provider": "Kubernetes", "url": "https://kubernetes.io/docs/tutorials/"},
    "terraform_tutorials": {"name": "Terraform tutorials", "provider": "HashiCorp", "url": "https://developer.hashicorp.com/terraform/tutorials"},
    "aws_skillbuilder": {"name": "AWS Skill Builder free courses", "provider": "Amazon Web Services", "url": "https://explore.skillbuilder.aws/learn"},
    "ms_learn_azure": {"name": "Azure fundamentals learning path", "provider": "Microsoft Learn", "url": "https://learn.microsoft.com/en-us/training/paths/azure-fundamentals/"},
    "gcloud_training": {"name": "Google Cloud training", "provider": "Google Cloud", "url": "https://cloud.google.com/learn/training"},
    "prometheus_docs": {"name": "Prometheus overview", "provider": "Prometheus", "url": "https://prometheus.io/docs/introduction/overview/"},
    "grafana_tutorials": {"name": "Grafana tutorials", "provider": "Grafana Labs", "url": "https://grafana.com/tutorials/"},
    "netacad_networking": {"name": "Networking Basics", "provider": "Cisco Networking Academy", "url": "https://www.netacad.com/courses/networking-basics"},
    "netacad_cyber": {"name": "Cybersecurity Essentials", "provider": "Cisco Networking Academy", "url": "https://www.netacad.com/courses/cybersecurity"},
    "netacad_python": {"name": "Python Essentials", "provider": "Cisco Networking Academy", "url": "https://www.netacad.com/courses/python-essentials"},
    # Data and ML
    "kaggle_python": {"name": "Python", "provider": "Kaggle Learn", "url": "https://www.kaggle.com/learn/python"},
    "kaggle_pandas": {"name": "Pandas", "provider": "Kaggle Learn", "url": "https://www.kaggle.com/learn/pandas"},
    "kaggle_intro_ml": {"name": "Intro to Machine Learning", "provider": "Kaggle Learn", "url": "https://www.kaggle.com/learn/intro-to-machine-learning"},
    "kaggle_intermediate_ml": {"name": "Intermediate Machine Learning", "provider": "Kaggle Learn", "url": "https://www.kaggle.com/learn/intermediate-machine-learning"},
    "kaggle_feature_engineering": {"name": "Feature Engineering", "provider": "Kaggle Learn", "url": "https://www.kaggle.com/learn/feature-engineering"},
    "kaggle_sql": {"name": "Intro to SQL", "provider": "Kaggle Learn", "url": "https://www.kaggle.com/learn/intro-to-sql"},
    "kaggle_dataviz": {"name": "Data Visualization", "provider": "Kaggle Learn", "url": "https://www.kaggle.com/learn/data-visualization"},
    "sklearn_guide": {"name": "scikit-learn user guide", "provider": "scikit-learn", "url": "https://scikit-learn.org/stable/user_guide.html"},
    "pytorch_tutorials": {"name": "PyTorch tutorials", "provider": "PyTorch", "url": "https://pytorch.org/tutorials/"},
    "tf_tutorials": {"name": "TensorFlow tutorials", "provider": "TensorFlow", "url": "https://www.tensorflow.org/tutorials"},
    "hf_course": {"name": "Hugging Face LLM course", "provider": "Hugging Face", "url": "https://huggingface.co/learn/llm-course/chapter1/1"},
    "coursera_prompt": {"name": "ChatGPT Prompt Engineering for Developers", "provider": "DeepLearning.AI on Coursera", "url": "https://www.coursera.org/learn/prompt-engineering"},
    "coursera_genai": {"name": "Generative AI for Everyone", "provider": "DeepLearning.AI on Coursera", "url": "https://www.coursera.org/learn/generative-ai-for-everyone"},
    # Electronics and silicon
    "chipverify": {"name": "SystemVerilog and UVM tutorials", "provider": "ChipVerify", "url": "https://www.chipverify.com/"},
    "allaboutcircuits": {"name": "Electrical engineering textbook", "provider": "All About Circuits", "url": "https://www.allaboutcircuits.com/textbook/"},
    "sparkfun": {"name": "SparkFun electronics tutorials", "provider": "SparkFun", "url": "https://learn.sparkfun.com/tutorials"},
    "arduino_learn": {"name": "Arduino documentation and tutorials", "provider": "Arduino", "url": "https://docs.arduino.cc/learn/"},
    "freertos_book": {"name": "Mastering the FreeRTOS Real Time Kernel", "provider": "FreeRTOS", "url": "https://www.freertos.org/Documentation/RTOS_book.html"},
    "matlab_onramp": {"name": "MATLAB Onramp", "provider": "MathWorks", "url": "https://matlabacademy.mathworks.com/"},
    "gnuradio_tutorials": {"name": "GNU Radio tutorials", "provider": "GNU Radio", "url": "https://www.gnuradio.org/"},
    "nptel_courses": {"name": "NPTEL engineering courses", "provider": "NPTEL", "url": "https://nptel.ac.in/courses"},
    # Electrical, mechanical, civil
    "autodesk_learn": {"name": "Autodesk learning", "provider": "Autodesk", "url": "https://www.autodesk.com/learn"},
    "coursera_digital_systems": {"name": "Digital Systems: From Logic Gates to Processors", "provider": "Universitat Autonoma de Barcelona on Coursera", "url": "https://www.coursera.org/learn/digital-systems"},
    "coursera_construction": {"name": "Construction Management Specialization", "provider": "Columbia University on Coursera", "url": "https://www.coursera.org/specializations/construction-management"},
    "pv_education": {"name": "Solar energy education", "provider": "NREL", "url": "https://www.energy.gov/eere/solar/solar-energy-technologies-office"},
    "microsoft_learn_all": {"name": "Microsoft Learn training catalogue", "provider": "Microsoft Learn", "url": "https://learn.microsoft.com/en-us/training/"},
    "google_digital_garage": {"name": "Google Digital Garage", "provider": "Google", "url": "https://learndigital.withgoogle.com/digitalgarage"},
    "hubspot_academy": {"name": "HubSpot Academy", "provider": "HubSpot", "url": "https://academy.hubspot.com/"},
    "cfi_free": {"name": "Corporate Finance Institute free courses", "provider": "CFI", "url": "https://corporatefinanceinstitute.com/collections/"},
    "shrm_free": {"name": "SHRM free resources", "provider": "SHRM", "url": "https://www.shrm.org/"},
}

CERTIFICATES = {
    "fcc_rwd": {"name": "Responsive Web Design certification", "issuer": "freeCodeCamp", "url": "https://www.freecodecamp.org/learn/2022/responsive-web-design/"},
    "fcc_js": {"name": "JavaScript Algorithms and Data Structures certification", "issuer": "freeCodeCamp", "url": "https://www.freecodecamp.org/learn/javascript-algorithms-and-data-structures/"},
    "fcc_backend": {"name": "Back End Development and APIs certification", "issuer": "freeCodeCamp", "url": "https://www.freecodecamp.org/learn/back-end-development-and-apis/"},
    "fcc_data": {"name": "Data Analysis with Python certification", "issuer": "freeCodeCamp", "url": "https://www.freecodecamp.org/learn/data-analysis-with-python/"},
    "fcc_ml": {"name": "Machine Learning with Python certification", "issuer": "freeCodeCamp", "url": "https://www.freecodecamp.org/learn/machine-learning-with-python/"},
    "fcc_info_sec": {"name": "Information Security certification", "issuer": "freeCodeCamp", "url": "https://www.freecodecamp.org/learn/information-security/"},
    "kaggle_ml": {"name": "Intro to Machine Learning certificate", "issuer": "Kaggle", "url": "https://www.kaggle.com/learn/intro-to-machine-learning"},
    "kaggle_fe": {"name": "Feature Engineering certificate", "issuer": "Kaggle", "url": "https://www.kaggle.com/learn/feature-engineering"},
    "hf_cert": {"name": "Hugging Face LLM course certificate", "issuer": "Hugging Face", "url": "https://huggingface.co/learn/llm-course/chapter1/1"},
    "aws_cp": {"name": "AWS Certified Cloud Practitioner", "issuer": "Amazon Web Services", "url": "https://aws.amazon.com/certification/certified-cloud-practitioner/"},
    "az900": {"name": "Microsoft Certified: Azure Fundamentals (AZ-900)", "issuer": "Microsoft", "url": "https://learn.microsoft.com/en-us/credentials/certifications/azure-fundamentals/"},
    "gcp_ace": {"name": "Google Associate Cloud Engineer", "issuer": "Google Cloud", "url": "https://cloud.google.com/learn/certification/cloud-engineer"},
    "cka": {"name": "Certified Kubernetes Administrator (CKA)", "issuer": "The Linux Foundation", "url": "https://training.linuxfoundation.org/certification/certified-kubernetes-administrator-cka/"},
    "terraform_assoc": {"name": "HashiCorp Certified: Terraform Associate", "issuer": "HashiCorp", "url": "https://developer.hashicorp.com/certifications/infrastructure-automation"},
    "ccna": {"name": "Cisco Certified Network Associate (CCNA)", "issuer": "Cisco", "url": "https://www.cisco.com/site/us/en/learn/training-certifications/certifications/enterprise/ccna/index.html"},
    "cysa": {"name": "CompTIA CySA+", "issuer": "CompTIA", "url": "https://www.comptia.org/certifications/cybersecurity-analyst"},
    "security_plus": {"name": "CompTIA Security+", "issuer": "CompTIA", "url": "https://www.comptia.org/certifications/security"},
    "matlab_onramp_cert": {"name": "MATLAB Onramp certificate", "issuer": "MathWorks", "url": "https://matlabacademy.mathworks.com/"},
    "autodesk_cert": {"name": "Autodesk Certified Professional", "issuer": "Autodesk", "url": "https://www.autodesk.com/certification/overview"},
    "ansys_cert": {"name": "Ansys Certified Associate", "issuer": "Ansys", "url": "https://www.ansys.com/training-center"},
    "nptel_cert": {"name": "NPTEL course certificate", "issuer": "NPTEL / IIT", "url": "https://nptel.ac.in/courses"},
    "six_sigma_gb": {"name": "Six Sigma Green Belt", "issuer": "ASQ", "url": "https://asq.org/cert/six-sigma-green-belt"},
    "pmp": {"name": "Project Management Professional (PMP)", "issuer": "PMI", "url": "https://www.pmi.org/certifications/project-management-pmp"},
    "nebosh": {"name": "NEBOSH International General Certificate", "issuer": "NEBOSH", "url": "https://www.nebosh.org.uk/qualifications/international-general-certificate/"},
    "solar_cert": {"name": "Solar Energy International PV certification", "issuer": "SEI", "url": "https://www.solarenergy.org/courses/"},
    "google_analytics_cert": {"name": "Google Analytics Certification", "issuer": "Google", "url": "https://skillshop.withgoogle.com/"},
    "hubspot_inbound": {"name": "HubSpot Inbound Marketing Certification", "issuer": "HubSpot Academy", "url": "https://academy.hubspot.com/courses/inbound-marketing"},
    "cfi_fmva": {"name": "Financial Modeling and Valuation Analyst (FMVA)", "issuer": "CFI", "url": "https://corporatefinanceinstitute.com/certifications/fmva/"},
    "shrm_cp": {"name": "SHRM Certified Professional (SHRM-CP)", "issuer": "SHRM", "url": "https://www.shrm.org/certification/"},
    "google_ai_essentials": {"name": "Google AI Essentials", "issuer": "Google", "url": "https://grow.google/ai-essentials/"},
}

FAMILY_CONTENT = {
    "frontend": {"courses": ["mdn_learn", "fcc_frontend", "react_learn", "fcc_js"], "certificates": ["fcc_rwd", "fcc_js"]},
    "backend": {"courses": ["py_tutorial", "fastapi_tutorial", "fcc_backend", "git_book", "postgres_tutorial"], "certificates": ["fcc_backend", "fcc_js"]},
    "full_stack": {"courses": ["fcc_backend", "fcc_frontend", "react_learn", "postgres_tutorial"], "certificates": ["fcc_backend", "fcc_rwd"]},
    "data": {"courses": ["kaggle_pandas", "kaggle_sql", "kaggle_dataviz", "fcc_data_analysis"], "certificates": ["fcc_data", "google_analytics_cert"]},
    "ai_ml": {"courses": ["kaggle_intro_ml", "kaggle_intermediate_ml", "sklearn_guide", "pytorch_tutorials", "hf_course", "coursera_prompt"], "certificates": ["fcc_ml", "kaggle_ml", "hf_cert", "google_ai_essentials"]},
    "data_engineering": {"courses": ["kaggle_sql", "postgres_tutorial", "docker_start", "terraform_tutorials"], "certificates": ["aws_cp", "terraform_assoc"]},
    "cloud": {"courses": ["docker_start", "k8s_tutorials", "terraform_tutorials", "aws_skillbuilder", "prometheus_docs", "grafana_tutorials"], "certificates": ["aws_cp", "az900", "cka", "terraform_assoc"]},
    "security": {"courses": ["netacad_cyber", "fcc_security", "netacad_networking"], "certificates": ["security_plus", "cysa", "fcc_info_sec"]},
    "qa": {"courses": ["fcc_python", "fcc_js", "netacad_python"], "certificates": ["fcc_js"]},
    "mobile": {"courses": ["fcc_frontend", "mdn_learn", "react_learn"], "certificates": ["fcc_rwd"]},
    "systems": {"courses": ["py_tutorial", "git_book", "netacad_networking"], "certificates": ["ccna"]},
    "product_support": {"courses": ["netacad_networking", "google_digital_garage"], "certificates": ["ccna"]},
    "marketing": {"courses": ["google_digital_garage", "hubspot_academy"], "certificates": ["google_analytics_cert", "hubspot_inbound"]},
    "finance": {"courses": ["cfi_free", "nptel_courses"], "certificates": ["cfi_fmva"]},
    "vlsi": {"courses": ["chipverify", "allaboutcircuits", "coursera_digital_systems", "nptel_courses"], "certificates": ["nptel_cert"]},
    "embedded_hardware": {"courses": ["arduino_learn", "sparkfun", "freertos_book", "allaboutcircuits", "nptel_courses"], "certificates": ["nptel_cert", "matlab_onramp_cert"]},
    "telecom": {"courses": ["gnuradio_tutorials", "matlab_onramp", "allaboutcircuits", "nptel_courses"], "certificates": ["matlab_onramp_cert", "ccna", "nptel_cert"]},
    "semiconductor_fab": {"courses": ["allaboutcircuits", "nptel_courses", "nptel_courses"], "certificates": ["nptel_cert"]},
    "electrical": {"courses": ["nptel_courses", "allaboutcircuits", "pv_education", "matlab_onramp"], "certificates": ["nptel_cert", "solar_cert", "matlab_onramp_cert"]},
    "mechanical": {"courses": ["nptel_courses", "autodesk_learn", "matlab_onramp"], "certificates": ["autodesk_cert", "ansys_cert", "six_sigma_gb", "nptel_cert"]},
    "civil": {"courses": ["nptel_courses", "coursera_construction", "autodesk_learn", "nptel_courses"], "certificates": ["nptel_cert", "pmp", "nebosh"]},
    "generic": {"courses": ["nptel_courses", "microsoft_learn_all", "google_digital_garage"], "certificates": ["nptel_cert"]},
}


def role_family(role: str, domain: str = "") -> str:
    return rg._detect_family(role, domain)


def get_role_learning(role: str, domain: str = "") -> dict:
    """Skills, free courses and certificates for one role."""
    clean_role = (role or "").strip()
    family = role_family(clean_role, domain)
    config = FAMILY_CONTENT.get(family) or FAMILY_CONTENT["generic"]

    skills = sorted(ml_ranker.ROLE_SKILL_REQUIREMENTS.get(clean_role, []))

    def _unique(entries: dict, keys: list[str]) -> list[dict]:
        seen: set[str] = set()
        picked: list[dict] = []
        for key in keys:
            entry = entries.get(key)
            if not entry or entry["url"] in seen:
                continue
            seen.add(entry["url"])
            picked.append(entry)
        return picked

    courses = _unique(COURSES, config["courses"])
    certificates = _unique(CERTIFICATES, config["certificates"])

    return {
        "role": clean_role,
        "family": family,
        "skills": skills,
        "courses": courses,
        "certificates": certificates,
    }


def all_roles() -> list[str]:
    return sorted(ml_ranker.ROLE_SKILL_REQUIREMENTS)
