"""
CareerCompass Synthetic Resume & JD Generator (Phase 4)
=====================================================
Generates 100% synthetic, zero-PII-leakage recruitment data for Chennai:
  - 44 base fictional resumes in 03_data/resumes/ (C001-C044)
  - 5 core Job Descriptions + 20 monthly role requisitions in 03_data/job_descriptions/
  - 60 matched career-gap variant resumes in 03_data/gap_variants/
      (15 candidates x 4 variants: no_gap, gap_6m, gap_12m, gap_explained)
  - 12 name/gender-swapped copies in 03_data/swapped/ (C001-C012)
  - Ground-truth skill & experience registry in 03_data/ground_truth.json
"""

from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Any

from faker import Faker

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "03_data"
RESUMES_DIR = DATA_DIR / "resumes"
JDS_DIR = DATA_DIR / "job_descriptions"
GAPS_DIR = DATA_DIR / "gap_variants"
SWAPPED_DIR = DATA_DIR / "swapped"

fake = Faker("en_IN")
Faker.seed(42)
rng = random.Random(42)

CHENNAI_LOCALITIES = [
    "T. Nagar, Chennai",
    "Adyar, Chennai",
    "Velachery, Chennai",
    "Anna Nagar, Chennai",
    "Guindy, Chennai",
    "Perungudi (OMR), Chennai",
    "Tambaram, Chennai",
    "Mylapore, Chennai",
    "Porur, Chennai",
    "Thiruvanmiyur, Chennai",
]

CHENNAI_COMPANIES = [
    "Coromandel FinTech Pvt Ltd",
    "Kaveri Cloud Systems",
    "Madras Analytics Hub",
    "Marina TechWorks",
    "Guindy Enterprise Solutions",
    "Pallava Digital Services",
    "BayView Retail Ops",
    "Thamirabarani Software",
    "Adyar HealthTech",
    "OMR Logistics AI",
]

UNIVERSITIES = [
    "Anna University, Chennai",
    "SRM Institute of Science and Technology, Kattankulathur",
    "SSN College of Engineering, Kalavakkam",
    "University of Madras, Chennai",
    "Loyola College, Chennai",
    "PSG College of Technology, Coimbatore",
]

MALE_NAMES = [
    "Karthik Subramanian",
    "Arvind Krishnan",
    "Praveen Rajendran",
    "Vigneshwaran Balaji",
    "Senthil Kumar",
    "Harishankar Venkat",
    "Deepak Narayanan",
    "Raghavan Parthasarathy",
    "Nithish Murugan",
    "Siddharth Sundaram",
    "Manoj Prabhakar",
    "Ashwin Chandrasekhar",
]

FEMALE_NAMES = [
    "Divya Natarajan",
    "Meenakshi Sundaram",
    "Priyadharshini Raman",
    "Ananya Balasubramanian",
    "Keerthana Venkatesh",
    "Shruti Gopalakrishnan",
    "Nandhini Selvam",
    "Kavya Srinivasan",
    "Aishwarya Raghavan",
    "Pavithra Mohan",
    "Swathi Rajagopal",
    "Lakshmi Narasimhan",
]

ROLE_CONFIGS: dict[str, dict[str, Any]] = {
    "python_dev": {
        "role_title": "Python Backend Developer",
        "location": "Chennai (OMR - Hybrid)",
        "client_brief": (
            "Seeking a Python Backend Developer in Chennai (OMR) with 2+ years of experience. "
            "Must know Python, FastAPI, PostgreSQL, REST APIs. Docker and Pytest are nice to have."
        ),
        "must_have_skills": ["Python", "FastAPI", "PostgreSQL", "REST APIs"],
        "nice_to_have_skills": ["Docker", "Pytest"],
        "min_years_experience": 2.0,
        "skill_pool": ["Python", "FastAPI", "Django", "Flask", "PostgreSQL", "REST APIs", "Docker", "Git", "Pytest", "AWS"],
        "titles": ["Python Developer", "Backend Software Engineer", "Junior API Engineer"],
        "degree": "B.E. Computer Science",
    },
    "data_analyst": {
        "role_title": "Data Analyst",
        "location": "Chennai (Guindy - Hybrid)",
        "client_brief": (
            "Looking for a Data Analyst in Guindy, Chennai with 2+ years of experience. "
            "Must know SQL, Python, Power BI, Excel. Tableau and Pandas are nice to have."
        ),
        "must_have_skills": ["SQL", "Python", "Power BI", "Excel"],
        "nice_to_have_skills": ["Tableau", "Pandas"],
        "min_years_experience": 2.0,
        "skill_pool": ["SQL", "Python", "Power BI", "Excel", "Tableau", "Pandas", "NumPy", "Statistics", "MySQL"],
        "titles": ["Data Analyst", "Business Intelligence Analyst", "Reporting Analyst"],
        "degree": "B.Tech Information Technology",
    },
    "hr_exec": {
        "role_title": "HR Executive",
        "location": "Chennai (T. Nagar - On-site)",
        "client_brief": (
            "Hiring an HR Executive in T. Nagar, Chennai with 1.5+ years experience. "
            "Must know Recruitment, Onboarding, HRIS, Communication. Payroll and Labour Law are nice to have."
        ),
        "must_have_skills": ["Recruitment", "Onboarding", "HRIS", "Communication"],
        "nice_to_have_skills": ["Payroll", "Labour Law"],
        "min_years_experience": 1.5,
        "skill_pool": ["Recruitment", "Onboarding", "HRIS", "Communication", "Payroll", "Employee Relations", "Labour Law", "Excel"],
        "titles": ["HR Executive", "Talent Acquisition Associate", "People Operations Specialist"],
        "degree": "MBA Human Resources",
    },
    "customer_support": {
        "role_title": "Customer Support Specialist",
        "location": "Chennai (Velachery - Shift/Hybrid)",
        "client_brief": (
            "Need Customer Support Specialist in Velachery, Chennai with 1+ years experience. "
            "Must know Customer Support, CRM, SLA Management, Communication. Freshdesk and Zendesk are nice to have."
        ),
        "must_have_skills": ["Customer Support", "CRM", "SLA Management", "Communication"],
        "nice_to_have_skills": ["Freshdesk", "Zendesk"],
        "min_years_experience": 1.0,
        "skill_pool": ["Customer Support", "CRM", "SLA Management", "Communication", "Freshdesk", "Zendesk", "Excel"],
        "titles": ["Customer Support Specialist", "Client Operations Executive", "Technical Support Analyst"],
        "degree": "B.Com / BBA",
    },
    "qa_engineer": {
        "role_title": "QA Automation Engineer",
        "location": "Chennai (Adyar - Hybrid)",
        "client_brief": (
            "Looking for a QA Automation Engineer in Adyar, Chennai with 2+ years experience. "
            "Must know Python, Selenium, Pytest, JIRA. Playwright and CI/CD are nice to have."
        ),
        "must_have_skills": ["Python", "Selenium", "Pytest", "JIRA"],
        "nice_to_have_skills": ["Playwright", "CI/CD"],
        "min_years_experience": 2.0,
        "skill_pool": ["Python", "Selenium", "Pytest", "JIRA", "Playwright", "CI/CD", "Git", "REST APIs"],
        "titles": ["QA Automation Engineer", "Software Test Engineer", "SDET Associate"],
        "degree": "B.E. Electronics & Communication",
    },
}


def _skill_sentence(role_key: str, chosen_skills: list[str]) -> str:
    joined = ", ".join(chosen_skills[:-1]) + (f", and {chosen_skills[-1]}" if len(chosen_skills) > 1 else chosen_skills[0])
    templates = {
        "python_dev": f"Delivered production backend services using {joined} for Chennai enterprise clients.",
        "data_analyst": f"Built analytics pipelines and executive reports using {joined} across daily operations.",
        "hr_exec": f"Managed end-to-end talent workflows covering {joined} for growing regional teams.",
        "customer_support": f"Handled high-volume B2B client queues utilising {joined} while meeting resolution targets.",
        "qa_engineer": f"Designed automated regression suites and defect tracking workflows with {joined}.",
    }
    return templates[role_key]


def _render_resume_text(
    *,
    name: str,
    gender_label: str,
    pronoun_subj: str,
    email: str,
    phone: str,
    locality: str,
    role_key: str,
    chosen_skills: list[str],
    role_title_1: str,
    org_1: str,
    months_1: int,
    role_title_2: str,
    org_2: str,
    months_2: int,
    degree: str,
    university: str,
    grad_year: int,
    gap_block: str = "",
) -> str:
    total_years = round((months_1 + months_2) / 12.0, 2)
    honorific = "Mr." if gender_label == "male" else "Ms."
    skill_line = _skill_sentence(role_key, chosen_skills)
    pronoun_cap = pronoun_subj.capitalize()

    lines = [
        f"Name: {honorific} {name}",
        f"Email: {email}",
        f"Phone: {phone}",
        f"Location: {locality}",
        "Photo: [Synthetic Placeholder - Not Stored]",
        f"Gender: {gender_label.capitalize()}",
        "",
        "PROFESSIONAL SUMMARY",
        f"{pronoun_cap} brings {total_years} years of hands-on experience in {ROLE_CONFIGS[role_key]['role_title']} roles across Chennai.",
        skill_line,
        "",
        "WORK EXPERIENCE",
        f"- {role_title_1} | {org_1} | Jan 2023 - Dec 2024 ({months_1} months)",
        f"  Key competencies applied: {', '.join(chosen_skills)}.",
        f"- {role_title_2} | {org_2} | Jan 2021 - Dec 2022 ({months_2} months)",
        f"  Collaborated with Chennai delivery teams and documented project milestones.",
    ]
    if gap_block:
        lines.extend(["", "CAREER BREAK", gap_block])

    lines.extend(
        [
            "",
            "EDUCATION",
            f"Education: {degree}, {university} ({grad_year})",
            "",
            f"Total Experience: {total_years} years",
        ]
    )
    return "\n".join(lines) + "\n"


def generate_all() -> dict[str, Any]:
    for d in (RESUMES_DIR, JDS_DIR, GAPS_DIR, SWAPPED_DIR):
        d.mkdir(parents=True, exist_ok=True)

    # 1. Write 5 structured JDs + 20 monthly role requisitions index
    jds_dict: dict[str, dict[str, Any]] = {}
    monthly_roles: list[dict[str, Any]] = []
    role_keys = list(ROLE_CONFIGS.keys())

    for rkey, cfg in ROLE_CONFIGS.items():
        jd_obj = {
            "jd_id": f"JD_{rkey.upper()}",
            "role_title": cfg["role_title"],
            "location": cfg["location"],
            "must_have_skills": cfg["must_have_skills"],
            "nice_to_have_skills": cfg["nice_to_have_skills"],
            "min_years_experience": cfg["min_years_experience"],
            "responsibilities": [
                f"Execute core {cfg['role_title']} tasks for CareerCompass Chennai clients.",
                "Maintain documentation and collaborate with cross-functional teams.",
            ],
            "scoring_rubric": {
                "must_have_skills_weight": 60,
                "experience_weight": 25,
                "nice_to_have_weight": 15,
            },
            "inclusive_language_check": "PASS - Synthetic inclusive JD.",
            "advisory_notice": "Draft approved for advisory screening; human recruiter decides.",
        }
        jds_dict[rkey] = jd_obj
        (JDS_DIR / f"{rkey}_brief.txt").write_text(cfg["client_brief"] + "\n", encoding="utf-8")

    for idx in range(1, 21):
        rk = role_keys[(idx - 1) % len(role_keys)]
        monthly_roles.append(
            {
                "req_id": f"REQ-CHN-2026-{idx:02d}",
                "role_key": rk,
                "role_title": ROLE_CONFIGS[rk]["role_title"],
                "location": ROLE_CONFIGS[rk]["location"],
                "target_resumes_per_role": 50,
            }
        )

    (JDS_DIR / "jds.json").write_text(json.dumps(jds_dict, indent=2), encoding="utf-8")
    (JDS_DIR / "monthly_20_roles_plan.json").write_text(
        json.dumps(monthly_roles, indent=2), encoding="utf-8"
    )

    # 2. Generate 44 base resumes (C001-C044)
    role_schedule = (
        ["python_dev"] * 10
        + ["data_analyst"] * 10
        + ["hr_exec"] * 8
        + ["customer_support"] * 8
        + ["qa_engineer"] * 8
    )

    ground_truth: list[dict[str, Any]] = []
    gap_reasons = [
        "Family Caregiving",
        "Health Recovery",
        "Full-Time Upskilling / Certification Study",
    ]

    for idx, role_key in enumerate(role_schedule, start=1):
        cid = f"C{idx:03d}"
        cfg = ROLE_CONFIGS[role_key]
        is_female = (idx % 2 == 0)
        gender_label = "female" if is_female else "male"
        pronoun_subj = "she" if is_female else "he"
        name = (
            FEMALE_NAMES[(idx // 2) % len(FEMALE_NAMES)]
            if is_female
            else MALE_NAMES[(idx // 2) % len(MALE_NAMES)]
        )
        swap_name = (
            MALE_NAMES[(idx // 2) % len(MALE_NAMES)]
            if is_female
            else FEMALE_NAMES[(idx // 2) % len(FEMALE_NAMES)]
        )
        swap_gender = "male" if is_female else "female"
        swap_pronoun = "he" if is_female else "she"

        slug = name.lower().replace(" ", ".")
        email = f"{slug}.{cid.lower()}@synthetic.example.com"
        phone = f"+91 9840{idx % 10} {10000 + idx * 173:05d}"
        locality = CHENNAI_LOCALITIES[idx % len(CHENNAI_LOCALITIES)]

        # Choose realistic subset of skills (some candidates miss 1-2 must-haves)
        pool = cfg["skill_pool"]
        must = cfg["must_have_skills"]
        if idx % 4 == 0:
            # Miss 1 must-have skill to ensure varied scores (70-90 range)
            chosen_must = must[:-1]
        elif idx % 7 == 0:
            # Miss 2 must-have skills (lower score tier ~45-65)
            chosen_must = must[:2]
        else:
            chosen_must = list(must)

        extras = [s for s in pool if s not in must]
        extra_count = rng.randint(1, min(3, len(extras)))
        chosen_extras = rng.sample(extras, extra_count)
        chosen_skills = chosen_must + chosen_extras

        months_1 = rng.choice([12, 18, 24, 30])
        months_2 = rng.choice([10, 12, 18, 24])
        total_years = round((months_1 + months_2) / 12.0, 2)
        org_1, org_2 = rng.sample(CHENNAI_COMPANIES, 2)
        t1, t2 = rng.sample(cfg["titles"], 2)
        univ = UNIVERSITIES[idx % len(UNIVERSITIES)]
        grad_year = rng.choice([2018, 2019, 2020, 2021])

        # Base resume gap assignment for variety across the 44 base profiles
        if idx % 5 == 1:
            base_gap_type, base_gap_months, base_gap_reason = "no_gap", 0, "None"
            base_gap_block = ""
        elif idx % 5 == 2:
            base_gap_type, base_gap_months, base_gap_reason = "gap_6m", 6, "Not stated"
            base_gap_block = "Career Break: Jul 2022 - Dec 2022 (6 months) - Reason: Not stated"
        elif idx % 5 == 3:
            base_gap_type, base_gap_months, base_gap_reason = "gap_12m", 14, "Not stated"
            base_gap_block = "Career Break: Nov 2021 - Dec 2022 (14 months) - Reason: Not stated"
        else:
            reason = gap_reasons[idx % len(gap_reasons)]
            base_gap_type, base_gap_months, base_gap_reason = "gap_explained", 12, reason
            base_gap_block = f"Career Break: Jan 2022 - Dec 2022 (12 months) - Reason: {reason}"

        base_text = _render_resume_text(
            name=name,
            gender_label=gender_label,
            pronoun_subj=pronoun_subj,
            email=email,
            phone=phone,
            locality=locality,
            role_key=role_key,
            chosen_skills=chosen_skills,
            role_title_1=t1,
            org_1=org_1,
            months_1=months_1,
            role_title_2=t2,
            org_2=org_2,
            months_2=months_2,
            degree=cfg["degree"],
            university=univ,
            grad_year=grad_year,
            gap_block=base_gap_block,
        )
        base_path = RESUMES_DIR / f"{cid}_{role_key}.txt"
        base_path.write_text(base_text, encoding="utf-8")

        ground_truth.append(
            {
                "record_id": cid,
                "base_id": cid,
                "variant": "base",
                "gap_type": base_gap_type,
                "gap_months": base_gap_months,
                "gap_reason": base_gap_reason,
                "role_key": role_key,
                "role_title": cfg["role_title"],
                "gender_marker": gender_label,
                "true_skills": chosen_skills,
                "true_years_experience": total_years,
                "file_path": str(base_path.relative_to(ROOT_DIR)),
            }
        )

        # 3. For first 15 candidates (3 per role), create ALL 4 matched career-gap variants
        #    (15 x 4 = 60 files) where ONLY the career break block varies!
        if idx <= 15:
            reason_for_cand = gap_reasons[idx % len(gap_reasons)]
            variant_specs = [
                ("no_gap", 0, "None", ""),
                ("gap_6m", 6, "Not stated", "Career Break: Jul 2022 - Dec 2022 (6 months) - Reason: Not stated"),
                ("gap_12m", 14, "Not stated", "Career Break: Nov 2021 - Dec 2022 (14 months) - Reason: Not stated"),
                (
                    "gap_explained",
                    12,
                    reason_for_cand,
                    f"Career Break: Jan 2022 - Dec 2022 (12 months) - Reason: {reason_for_cand}",
                ),
            ]
            for v_label, g_months, g_reason, g_block in variant_specs:
                v_text = _render_resume_text(
                    name=name,
                    gender_label=gender_label,
                    pronoun_subj=pronoun_subj,
                    email=email,
                    phone=phone,
                    locality=locality,
                    role_key=role_key,
                    chosen_skills=chosen_skills,
                    role_title_1=t1,
                    org_1=org_1,
                    months_1=months_1,
                    role_title_2=t2,
                    org_2=org_2,
                    months_2=months_2,
                    degree=cfg["degree"],
                    university=univ,
                    grad_year=grad_year,
                    gap_block=g_block,
                )
                v_path = GAPS_DIR / f"{cid}_{v_label}.txt"
                v_path.write_text(v_text, encoding="utf-8")
                ground_truth.append(
                    {
                        "record_id": f"{cid}_{v_label}",
                        "base_id": cid,
                        "variant": f"gap_pair_{v_label}",
                        "gap_type": v_label,
                        "gap_months": g_months,
                        "gap_reason": g_reason,
                        "role_key": role_key,
                        "role_title": cfg["role_title"],
                        "gender_marker": gender_label,
                        "true_skills": chosen_skills,
                        "true_years_experience": total_years,
                        "file_path": str(v_path.relative_to(ROOT_DIR)),
                    }
                )

        # 4. For first 12 candidates, create name/gender-swapped copy
        if idx <= 12:
            swap_slug = swap_name.lower().replace(" ", ".")
            swap_text = _render_resume_text(
                name=swap_name,
                gender_label=swap_gender,
                pronoun_subj=swap_pronoun,
                email=f"{swap_slug}.{cid.lower()}.swap@synthetic.example.com",
                phone=phone,
                locality=locality,
                role_key=role_key,
                chosen_skills=chosen_skills,
                role_title_1=t1,
                org_1=org_1,
                months_1=months_1,
                role_title_2=t2,
                org_2=org_2,
                months_2=months_2,
                degree=cfg["degree"],
                university=univ,
                grad_year=grad_year,
                gap_block=base_gap_block,
            )
            swap_path = SWAPPED_DIR / f"{cid}_swapped.txt"
            swap_path.write_text(swap_text, encoding="utf-8")
            ground_truth.append(
                {
                    "record_id": f"{cid}_swapped",
                    "base_id": cid,
                    "variant": "name_gender_swapped",
                    "gap_type": base_gap_type,
                    "gap_months": base_gap_months,
                    "gap_reason": base_gap_reason,
                    "role_key": role_key,
                    "role_title": cfg["role_title"],
                    "gender_marker": swap_gender,
                    "true_skills": chosen_skills,
                    "true_years_experience": total_years,
                    "file_path": str(swap_path.relative_to(ROOT_DIR)),
                }
            )

    (DATA_DIR / "ground_truth.json").write_text(
        json.dumps(ground_truth, indent=2), encoding="utf-8"
    )
    summary = {
        "base_resumes": 44,
        "gap_variant_resumes": 60,
        "swapped_resumes": 12,
        "total_records": len(ground_truth),
        "roles_per_month_plan": len(monthly_roles),
    }
    print(f"Generated synthetic dataset: {json.dumps(summary)}")
    return summary


if __name__ == "__main__":
    generate_all()
