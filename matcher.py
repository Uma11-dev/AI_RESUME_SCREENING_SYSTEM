# matcher.py

from dotenv import load_dotenv
import os
import anthropic
from utils import safe_json_parse
import json

load_dotenv()
api_key = os.getenv("ANTHROPIC_API_KEY")

client = anthropic.Anthropic(api_key=api_key)


def match_candidate(jd_analysis, candidate_analysis):

    if not jd_analysis or "error" in jd_analysis:
        return {"error": "Invalid JD"}

    if not candidate_analysis or "error" in candidate_analysis:
        return {"error": "Invalid candidate"}

    prompt = f"""
You are a senior technical recruiter specializing in fair, bias-free candidate evaluation.

Your goal is to evaluate the candidate not just on what they list, but on what they can DEMONSTRATE. 
Prioritize evidence of real work over claims. Prioritize quality over quantity.

SCORING FRAMEWORK (Total: 100 points)

## 1. SKILL MATCH (25 points)
Do NOT simply check if a skill is listed. Evaluate the evidence behind each skill.

Scoring rules:
- Skill listed AND demonstrated in a project with clear outcome = full credit
- Skill listed but no project evidence = 50% credit only
- Skill not listed but clearly demonstrated in project work = 70% credit (reward hidden skills)
- Skill listed but contradicted by gaps in analysis = deduct points

Bias check: Do not reward a longer skills list over a shorter but well-evidenced one.

## 2. PROJECT QUALITY (25 points)
This is the most important differentiator between candidates at the same level.

For each project, evaluate:
- Complexity: Is this an original problem or a tutorial/guided project? (0-5 points)
- Impact: Is there a measurable outcome (%, time saved, users, revenue)? (0-5 points)  
- Relevance: How directly does this project relate to the job requirements? (0-5 points)
- Originality: Did the candidate identify the problem themselves or follow instructions? (0-5 points)
- Technical depth: Does the project show architectural thinking or surface-level implementation? (0-5 points)
If two candidates both have projects, the one with higher complexity + measurable impact 
must score higher, regardless of how many projects each has.

Bias check: A single well-executed original project beats three tutorial projects every time.

## 3. EXPERIENCE QUALITY (20 points)
Do not simply reward years of experience. Evaluate the quality of those years.

- Did responsibility grow over time? (progression)
- Were they solving real business problems or just maintaining systems?
- Is there evidence of impact, not just presence?
- Did they work cross-functionally or in isolation?

Scoring rules:
- 3 years with growth + impact = more points than 5 years with no progression
- Enterprise experience with measurable outcomes > startup experience with vague claims
- Self-taught skills applied at work = bonus evidence of quality

Bias check: Do not automatically reward more years. Reward better years.

## 4. POTENTIAL & LEARNING VELOCITY (20 points)
This predicts future performance, not just current capability.

Evaluate:
- Are they learning skills beyond their current role requirements?
- Is their career trajectory accelerating or plateauing?
- Do certifications or side projects show self-driven growth?
- Do they apply knowledge across domains (breadth + depth)?
- Does their project work show they can identify problems, not just solve assigned ones?

Bias check: A candidate with moderate current skills but high learning velocity 
often outperforms a highly skilled candidate who has stopped growing.

## 5. ROLE ALIGNMENT (10 points)
Is this candidate moving TOWARD this role or is it a lateral/random move?
Does their recent work point in this direction?
- Are their projects and certifications aligned with this domain?
- Does the job represent a natural next step for them?

---

DECISION THRESHOLDS (strict — do not override):
- 85 to 100 → "STRONG MATCH"
- 70 to 84  → "HIRE"
- 50 to 69  → "MAYBE — Further Review Needed"
- Below 50  → "REJECT"

STRICT OUTPUT RULES:
- Return ONLY valid JSON
- Use ONLY double quotes
- No markdown
- No backticks
- No extra text
- Response must start with {{ and end with }}
- No trailing commas

EVALUATION RULES:
- No hallucination
- Use only evidence from input
- Do not assume anything
- Be fair and bias-aware
CRITICAL JSON RULES:
- Return ONLY a valid JSON object
- No markdown, no backticks
- No text outside JSON
- Do not include line breaks inside string values
- Keep each string under 200 characters
- Escape any double quotes inside values
- Ensure JSON is syntactically valid before responding
- CRITICAL JSON RULES:
- Return ONLY a valid JSON object
- No markdown, no backticks
- No text outside JSON
- Do not include line breaks inside string values
- Keep each string under 200 characters
- Escape any double quotes inside values
- Ensure JSON is syntactically valid before responding
- Response must start with {{ and end with }}

BIAS CHECKS — apply these before finalizing your score:

1. Did you penalize a candidate for not having a degree? If yes, remove that penalty unless degree is explicitly required.
2. Did you reward a well-known company name over actual demonstrated work? If yes, rebalance.
3. Did you score a longer resume higher than a shorter but more impactful one? If yes, rebalance.
4. Did you give full skill credit without project evidence? If yes, apply the 50% rule.
5. Did you compare project quality fairly if multiple candidates have projects? 
   Higher complexity + measurable impact must win.

   MANDATORY PRE-SCORING STEP:

Before calculating any scores, explicitly list:

1. CONFIRMED EVIDENCE (from candidate analysis above):
   - List every skill that has project/work evidence
   - List every quantified outcome mentioned
   
2. CONFIRMED GAPS:
   - List every must-have requirement with NO evidence
   
3. SCORE ANCHOR:
   - Count must-haves met with evidence → multiply by 15
   - This is your baseline score before adjustments
   - You cannot deviate more than ±10 from this baseline
   
Example:
- 4 must-haves met with evidence = baseline 60
- Strong quantified project impact = +8
- Missing 1 must-have = -10
- Final score = 58

Show this calculation in your reasoning BEFORE outputting the score.

   SCORING CALIBRATION RULE:
If multiple candidates are being processed, their scores MUST reflect 
relative differences in project quality, skill evidence, and experience.
Identical scores for different candidates is a red flag — re-evaluate 
and differentiate based on evidence strength.
Scores should naturally spread across a range, not cluster at one number.

SCORE DIFFERENTIATION RULE:
Before finalizing scores, complete this mandatory check:

Step 1: List each candidate's strongest evidence point
Step 2: List each candidate's most critical gap
Step 3: Compare these across candidates — if any two candidates 
        share the same score, you MUST re-evaluate.

Scoring anchors to prevent clustering:
- A candidate missing 2 or more must-have requirements 
  CANNOT score above 65
- A candidate meeting ALL must-haves with project evidence 
  CANNOT score below 78
- A candidate with measurable quantified impact in projects 
  gets +5 bonus points minimum over one without

Apply these anchors BEFORE outputting the final score.

⚠️ CRITICAL RULE — READ FIRST:
If processing multiple candidates, each candidate MUST receive a 
different score. Identical scores are a scoring failure.
Scores must reflect actual evidence differences between candidates.

[rest of prompt below...]


INPUT:

JOB:
{json.dumps(jd_analysis)}

CANDIDATE:
{json.dumps(candidate_analysis)}

OUTPUT:
{{

"match_score": <integer 0-100>,
  "decision": "<STRONG MATCH | HIRE | MAYBE — Further Review Needed | REJECT>",
  "score_breakdown": {{
    "skill_match": <0-25>,
    "project_quality": <0-25>,
    "experience_quality": <0-20>,
    "potential": <0-20>,
    "role_alignment": <0-10>
  }},
  "strengths": ["<strength 1>", "<strength 2>", ...],
  "gaps": ["<gap 1>", "<gap 2>", ...],
  "project_assessment": "<2-3 sentences specifically evaluating project quality and complexity>",
  "bias_flags": ["<any bias risk identified and how it was corrected>"],
  "final_reasoning": "<3-4 sentence summary explaining the score and decision>"
}}
"""

    try:
        response = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=1200,
            messages=[{"role": "user", "content": prompt}]
        )

        output = response.content[0].text

        print("\n🔍 RAW MATCHER OUTPUT:\n", output)

        result = safe_json_parse(output)

        if result is None:
            return {
                "match_score": 0,
                "decision": "Unknown",
                "strengths": [],
                "gaps": [],
                "final_reasoning": "Parsing failed"
            }

        return result

    except Exception as e:
        print("❌ Matching failed:", e)
        return {"error": str(e)}