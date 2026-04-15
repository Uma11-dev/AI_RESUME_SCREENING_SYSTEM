from dotenv import load_dotenv
import os
import anthropic
import json
import re

load_dotenv()
api_key = os.getenv("ANTHROPIC_API_KEY")

if not api_key:
    raise ValueError("❌ ANTHROPIC_API_KEY not found in .env file")

client = anthropic.Anthropic(api_key=api_key)


def analyze_jd_with_llm(jd_text):

    prompt = f"""
You are an AI Hiring Intelligence System.

Your goal is to extract structured insights from a job description WITHOUT hallucinating.

----------------------------
STRICT RULES (VERY IMPORTANT)
----------------------------

1. DO NOT GUESS
- If information is missing → return empty list or "unknown"

2. EVIDENCE ONLY
- Every output must be:
  a) Directly stated in the JD
  OR
  b) Clearly inferred from JD context

3. MARK EVERYTHING
Each field must include:
- value
- source: "explicit" or "inferred"
- confidence: "high", "medium", "low"

4. NO ASSUMPTIONS
- Do not assume tools, skills, or experience not mentioned

----------------------------
TASK
----------------------------

Extract:

- required_skills
- core_responsibilities
- experience_level
- must_have_requirements
- good_to_have
- success_signals
- role_complexity

----------------------------
JOB DESCRIPTION:
----------------------------
{jd_text}

----------------------------
OUTPUT FORMAT (STRICT JSON)
----------------------------

{{
  "required_skills": [
    {{"value": "", "source": "", "confidence": ""}}
  ],
  "core_responsibilities": [
    {{"value": "", "source": "", "confidence": ""}}
  ],
  "experience_level": {{
    "value": "",
    "source": "",
    "confidence": ""
  }},
  "must_have_requirements": [
    {{"value": "", "source": "", "confidence": ""}}
  ],
  "good_to_have": [
    {{"value": "", "source": "", "confidence": ""}}
  ],
  "success_signals": [
    {{"value": "", "source": "", "confidence": ""}}
  ],
  "role_complexity": {{
    "value": "",
    "source": "",
    "confidence": ""
  }}
}}
"""

    try:
        response = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=1200,
            messages=[{"role": "user", "content": prompt}]
        )

        output = response.content[0].text

        # Extract JSON safely
        json_match = re.search(r"\{.*\}", output, re.DOTALL)

        if json_match:
            clean_json = json_match.group(0)
            return json.loads(clean_json)
        else:
            print("⚠️ No JSON found in JD response")
            print(output)
            return {}

    except Exception as e:
        print("❌ JD Analysis failed:", e)
        return {}