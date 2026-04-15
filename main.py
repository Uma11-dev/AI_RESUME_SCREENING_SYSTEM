from dotenv import load_dotenv
import os
import re
import fitz
import pdfplumber
import spacy

from LLM_Analyzer import analyze_resume_with_llm
from JD_Analyzer import analyze_jd_with_llm
from matcher import match_candidate
from interview_generator import generate_interview_questions
from task_generator import generate_task

load_dotenv()
api_key = os.getenv("ANTHROPIC_API_KEY")
if not api_key:
    raise ValueError("ANTHROPIC_API_KEY not found in .env file")

nlp = spacy.load("en_core_web_sm")

# ─────────────────────────────────────────────────────────────────
# JOB DESCRIPTION
# ─────────────────────────────────────────────────────────────────
jd_text = """
Job Title: AI Automation Engineer
Location: Bangalore / Remote
Experience Required: 1-3 years

Job Summary:
We are seeking an AI Automation Engineer with experience in Python, Machine Learning, and API integrations.

Skills:
Python, Machine Learning, SQL, Power Automate, API Integration
"""

MUST_HAVES = ["Python", "Machine Learning", "API Integration", "SQL"]

print("\n🔍 Analyzing Job Description...")
jd_analysis = analyze_jd_with_llm(jd_text)

# ─────────────────────────────────────────────────────────────────
# CONFIG
# ─────────────────────────────────────────────────────────────────
RESUME_FOLDER = "resume"
OUTPUT_FOLDER = "outputs"
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

# ─────────────────────────────────────────────────────────────────
# TEXT EXTRACTION
# ─────────────────────────────────────────────────────────────────
def extract_text_from_pymupdf(file_path):
    doc = fitz.open(file_path)
    text = "".join(page.get_text() for page in doc)
    doc.close()
    return text

def extract_text_from_pdfplumber(file_path):
    text = ""
    with pdfplumber.open(file_path) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"
    return text

def extract_resume_text(file_path):
    text = extract_text_from_pymupdf(file_path)
    if len(text.strip()) < 100:
        print(f"⚠️  PyMuPDF weak output, switching to pdfplumber for {file_path}")
        text = extract_text_from_pdfplumber(file_path)
    return text

# ─────────────────────────────────────────────────────────────────
# NAME CLEANER
# ─────────────────────────────────────────────────────────────────
def clean_candidate_name(file_name: str) -> str:
    name = os.path.splitext(file_name)[0]
    name = re.sub(r"(?i)^(name|resume|cv)[_:\s-]+", "", name).strip()
    name = re.sub(r"(?i)\s+(sample\d*|v\d+|final|updated|new|copy|\d+)$", "", name).strip()
    name = re.sub(r"[_]+", " ", name)
    name = re.sub(r"\s{2,}", " ", name).strip()
    return name.title()

# ─────────────────────────────────────────────────────────────────
# Scoring enforcement
# ─────────────────────────────────────────────────────────────────
def count_must_haves_met(candidate_analysis: dict, must_haves: list) -> int:
    raw_skills = candidate_analysis.get("skills", [])
    skills_text = " ".join(
        s if isinstance(s, str) else " ".join(str(v) for v in s.values())
        for s in raw_skills
    ).lower()

    strengths_text = " ".join(
        s if isinstance(s, str) else s.get("strength", "") + " " + s.get("evidence", "")
        for s in candidate_analysis.get("strengths", [])
    ).lower()

    combined = skills_text + " " + strengths_text
    return sum(1 for mh in must_haves if mh.lower() in combined)


def apply_must_have_penalty(match_result: dict, must_haves_met: int, total: int) -> dict:
    score = match_result.get("match_score", 0)

    if must_haves_met >= total:
        pass  # No cap

    elif must_haves_met == total - 1:
        if score > 80:
            match_result["match_score"] = 80
            match_result["_score_adjusted"] = True
            match_result["_adjustment_reason"] = f"Capped at 80: meets {must_haves_met}/{total} must-haves"
        match_result["decision"] = "HIRE"
        match_result["_must_have_note"] = (
            f"Meets {must_haves_met} of {total} must-haves. "
            "Missing 1 required skill — verify in interview before final offer."
        )

    elif must_haves_met == total - 2:
        if score > 65:
            match_result["match_score"] = 65
            match_result["_score_adjusted"] = True
            match_result["_adjustment_reason"] = f"Capped at 65: meets only {must_haves_met}/{total} must-haves"
        match_result["decision"] = "MAYBE — Further Review Needed"
        match_result["_must_have_note"] = (
            f"Only {must_haves_met} of {total} must-haves confirmed. "
            "Missing critical skills — further review required."
        )

    else:
        if score > 45:
            match_result["match_score"] = 45
            match_result["_score_adjusted"] = True
            match_result["_adjustment_reason"] = f"Capped at 45: meets only {must_haves_met}/{total} must-haves"
        match_result["decision"] = "REJECT"
        match_result["_must_have_note"] = (
            f"Only {must_haves_met} of {total} must-haves confirmed. "
            "Does not meet baseline requirements for this role."
        )

    return match_result

# ─────────────────────────────────────────────────────────────────
# DIFFERENTIATION & RANKING
# ─────────────────────────────────────────────────────────────────
def enforce_differentiation(results: list) -> list:
    if not results:
        return results

    results = sorted(results, key=lambda x: x["match_score"], reverse=True)

    for r in results:
        bd = r.get("score_breakdown", {})
        r["_tiebreaker"] = round(
            bd.get("project_quality", 0) * 0.5
            + bd.get("potential", 0) * 0.3
            + bd.get("role_alignment", 0) * 0.2,
            2,
        )

    results = sorted(results, key=lambda x: (x["match_score"], x["_tiebreaker"]), reverse=True)

    for i in range(1, len(results)):
        if results[i - 1]["match_score"] - results[i]["match_score"] < 2:
            results[i]["match_score"] = results[i - 1]["match_score"] - 2
            results[i]["_score_adjusted"] = True

    for r in results:
        if not r.get("_must_have_note"):
            s = r["match_score"]
            if s >= 85:   r["decision"] = "STRONG MATCH"
            elif s >= 70: r["decision"] = "HIRE"
            elif s >= 50: r["decision"] = "MAYBE — Further Review Needed"
            else:         r["decision"] = "REJECT"

    return results

# ─────────────────────────────────────────────────────────────────
# DEEP REPORT HELPERS
# ─────────────────────────────────────────────────────────────────
DECISION_ICONS = {
    "STRONG MATCH":                  "🟢",
    "HIRE":                          "🟡",
    "MAYBE — Further Review Needed": "🟠",
    "REJECT":                        "🔴",
}

def _wrap(text: str, width=88, indent=4) -> list:
    pad = " " * indent
    words = text.split()
    line, lines = [], []
    for word in words:
        if len(" ".join(line + [word])) > width:
            lines.append(pad + " ".join(line))
            line = [word]
        else:
            line.append(word)
    if line:
        lines.append(pad + " ".join(line))
    return lines

def _section(title: str) -> None:
    print(f"\n  {'─' * 60}")
    print(f"  ▸ {title}")
    print(f"  {'─' * 60}")

def _bullet_list(items, indent=4) -> None:
    pad = " " * indent
    for item in items:
        text = (
            item if isinstance(item, str)
            else item.get("strength") or item.get("gap") or str(item)
        )
        lines = _wrap(text, width=86, indent=indent + 2)
        for j, l in enumerate(lines):
            prefix = f"{pad}• " if j == 0 else f"{pad}  "
            print(prefix + l.strip())

def _print_interview_questions(questions) -> None:
    categories = {
        "validation_questions":  "Validation  — confirm what's claimed",
        "gap_questions":         "Gap probing — surface what's missing",
        "depth_questions":       "Depth       — test real understanding",
        "real_world_questions":  "Real-world  — situational judgment",
    }
    if isinstance(questions, dict):
        for key, label in categories.items():
            items = questions.get(key, [])
            if not items:
                continue
            print(f"\n    [{label}]")
            for item in items:
                q = item if isinstance(item, str) else item.get("question") or item.get("q") or str(item)
                lines = _wrap(q, width=84, indent=9)
                for j, l in enumerate(lines):
                    prefix = "      Q: " if j == 0 else "         "
                    print(prefix + l.strip())
    elif isinstance(questions, list):
        for item in questions:
            q = item if isinstance(item, str) else item.get("question", str(item))
            lines = _wrap(q, width=84, indent=9)
            for j, l in enumerate(lines):
                prefix = "      Q: " if j == 0 else "         "
                print(prefix + l.strip())

# ─────────────────────────────────────────────────────────────────
# DEEP CANDIDATE REPORT
# ─────────────────────────────────────────────────────────────────
def generate_final_report(results: list) -> None:
    results = enforce_differentiation(results)

    print("\n\n" + "█" * 70)
    print("  HIRING DECISION REPORT")
    print("█" * 70)
    print(f"  Role           : AI Automation Engineer")
    print(f"  Must-haves     : {', '.join(MUST_HAVES)}")
    print(f"  Candidates     : {len(results)}")

    for rank, r in enumerate(results, 1):
        name     = r.get("name", "Unknown")
        score    = r["match_score"]
        decision = r["decision"]
        icon     = DECISION_ICONS.get(decision, "⚪")
        bd       = r.get("score_breakdown", {})
        adjusted = "  (score adjusted for differentiation)" if r.get("_score_adjusted") else ""

        print(f"\n\n{'═' * 70}")
        print(f"  CANDIDATE #{rank}  ·  {name}")
        print(f"{'═' * 70}")

        # Decision header
        print(f"\n  {icon}  {decision}")
        print(f"      Score: {score}/100{adjusted}")
        if r.get("_must_have_note"):
            print(f"\n      ⚠️  {r['_must_have_note']}")
        if r.get("_adjustment_reason"):
            print(f"      📉  {r['_adjustment_reason']}")

        # Score breakdown bar chart
        if bd:
            _section("SCORE BREAKDOWN")
            labels = {
                "skill_match":        "Skill match",
                "project_quality":    "Project quality",
                "experience_quality": "Experience quality",
                "potential":          "Growth potential",
                "role_alignment":     "Role alignment",
            }
            for key, label in labels.items():
                val = bd.get(key, 0)
                filled = round(val * 20 / 25)     # scale to 20 chars
                bar = "█" * filled + "░" * (20 - filled)
                print(f"    {label:<22} {val:>2}/25  [{bar}]")

        # Strengths
        strengths = r.get("strengths", [])
        if strengths:
            _section("WHAT WORKS IN THEIR FAVOUR")
            _bullet_list(strengths)

        # Gaps
        gaps = r.get("gaps", [])
        if gaps:
            _section("RISKS & GAPS TO PROBE")
            _bullet_list(gaps)

        # Project assessment
        pa = r.get("project_assessment", "")
        if pa:
            _section("PROJECT WORK ASSESSMENT")
            for line in _wrap(pa, width=86, indent=4):
                print(line)

        # Hiring rationale
        fr = r.get("final_reasoning", "")
        if fr:
            _section("HIRING RATIONALE")
            for line in _wrap(fr, width=86, indent=4):
                print(line)

        # Interview guide
        iq = r.get("interview_questions")
        if iq:
            _section("INTERVIEW GUIDE")
            _print_interview_questions(iq)

        # Screening task (only for MAYBE / borderline)
        task = r.get("task")
        if task:
            _section("SCREENING TASK  (send before interview)")
            task_text = task if isinstance(task, str) else str(task)
            for line in task_text.splitlines():
                print(f"    {line}")

        # Bias audit
        bias_flags = r.get("bias_flags", [])
        if bias_flags:
            _section("BIAS AUDIT LOG")
            for flag in bias_flags:
                print(f"    ✓ {flag if isinstance(flag, str) else str(flag)}")

    # Final leaderboard — compact, comes last
    print(f"\n\n{'█' * 70}")
    print("  SUMMARY  (ranked by adjusted score)")
    print(f"{'█' * 70}")
    for rank, r in enumerate(results, 1):
        icon = DECISION_ICONS.get(r["decision"], "⚪")
        adj  = "*" if r.get("_score_adjusted") else " "
        print(f"  #{rank}  {icon}  {r.get('name','Unknown'):<26} {r['match_score']}{adj}  {r['decision']}")
    print(f"\n  * Score adjusted based on must-have coverage")
    print(f"{'█' * 70}\n")


# ─────────────────────────────────────────────────────────────────
# MAIN PIPELINE
# ─────────────────────────────────────────────────────────────────
print("\n📂 Processing Resumes...\n")

all_results = []

for file_name in os.listdir(RESUME_FOLDER):
    if not file_name.lower().endswith(".pdf"):
        continue

    print("\n==============================")
    print(f"📄 Processing: {file_name}")

    file_path = os.path.join(RESUME_FOLDER, file_name)

    # Step 1: Extract text
    resume_text = extract_resume_text(file_path)

    # Step 2: LLM resume analysis
    try:
        candidate_analysis = analyze_resume_with_llm(resume_text)
    except Exception as e:
        print(f"❌ LLM Resume Analysis failed: {e}")
        continue

    print("\n🧠 Candidate Analysis:")
    print(candidate_analysis)

    # Step 3: Must-have check
    must_haves_met = count_must_haves_met(candidate_analysis, MUST_HAVES)
    print(f"\n✅ Must-haves met: {must_haves_met}/{len(MUST_HAVES)}")

    # Step 4: Match against JD
    try:
        match_result = match_candidate(jd_analysis, candidate_analysis)
    except Exception as e:
        print(f"❌ Matching failed: {e}")
        continue

    # Step 5: Apply must-have scoring caps
    match_result = apply_must_have_penalty(match_result, must_haves_met, len(MUST_HAVES))

    print("\n📊 Match Result:")
    print(match_result)

    # Step 6: Interview questions
    try:
        interview_questions = generate_interview_questions(candidate_analysis, jd_analysis)
        print("\n🎯 Interview Plan:")
        print(interview_questions)
    except Exception as e:
        print(f"⚠️  Interview generation failed: {e}")
        interview_questions = {}

    # Step 7: Screening task for borderline / low-scoring candidates
    score    = match_result.get("match_score", 100)
    decision = match_result.get("decision", "")
    task     = None

    if score < 70 or "MAYBE" in decision or "REJECT" in decision:
        try:
            task = generate_task(candidate_analysis, jd_analysis)   # fixed: pass jd_analysis
            print(f"\n📝 Screening Task Generated for {file_name}")
        except Exception as e:
            print(f"⚠️  Task generation failed: {e}")

    # Step 8: Collect result
    all_results.append({
        "name": clean_candidate_name(file_name),
        **match_result,
        "strengths":           match_result.get("strengths", candidate_analysis.get("strengths", [])),
        "gaps":                match_result.get("gaps",      candidate_analysis.get("gaps", [])),
        "interview_questions": interview_questions,
        "task":                task,
    })

# ─────────────────────────────────────────────────────────────────
# FINAL REPORT
# ─────────────────────────────────────────────────────────────────
if all_results:
    generate_final_report(all_results)
else:
    print("⚠️  No candidates processed successfully.")
