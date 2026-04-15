from dotenv import load_dotenv
import os
import anthropic
import json
import re

load_dotenv()
api_key = os.getenv("ANTHROPIC_API_KEY")

client = anthropic.Anthropic(api_key=api_key)


def generate_task(candidate_analysis, jd_analysis):

    prompt = f"""
You are an AI Career Development Intelligence System.

Your role is to generate a PERSONALIZED skill-gap improvement plan for a candidate.

This is NOT generic advice.

----------------------------
OBJECTIVE:
----------------------------

Design a targeted learning and improvement roadmap that:

- Addresses specific gaps between candidate and job requirements
- Is tailored to the candidate’s current skill level
- Focuses on practical, real-world skill building
- Builds depth, not just surface knowledge
- Is achievable and structured

----------------------------
INPUT:
----------------------------

JOB REQUIREMENTS:
{json.dumps(jd_analysis, indent=2)}

CANDIDATE PROFILE:
{json.dumps(candidate_analysis, indent=2)}

----------------------------
INSTRUCTIONS:
----------------------------

1. GAP IDENTIFICATION
- Identify critical missing or weak capabilities

2. CONTEXTUAL TASK DESIGN
- Tasks must align with candidate’s current level
- Avoid suggesting overly advanced or irrelevant tasks

3. REAL-WORLD APPLICATION
- Focus on hands-on tasks, not just theory

4. PROGRESSION
- Start simple → increase complexity

5. EVIDENCE BUILDING
- Tasks should help candidate demonstrate capability in interviews

6. NO GENERIC ADVICE
- Avoid vague suggestions like "learn Python"
- Be specific and actionable

----------------------------
OUTPUT FORMAT (STRICT JSON):
----------------------------

{{
  "gap_summary": [],
  "learning_plan": [
    {{
      "skill": "",
      "why_important": "",
      "tasks": [
        "Task 1",
        "Task 2",
        "Task 3"
      ],
      "expected_outcome": ""
    }}
  ],
  "priority_order": [],
  "estimated_timeline": "",
  "final_guidance": ""
}}
"""

    try:
        response = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=900,
            messages=[{"role": "user", "content": prompt}]
        )

        output = response.content[0].text

        # Extract JSON safely
        json_match = re.search(r"\{.*\}", output, re.DOTALL)

        if json_match:
            clean_json = json_match.group(0)
            return json.loads(clean_json)
        else:
            print("⚠️ No JSON found in task response")
            print("RAW:", output)
            return {}

    except Exception as e:
        print("❌ Task generation failed:", e)
        return {}