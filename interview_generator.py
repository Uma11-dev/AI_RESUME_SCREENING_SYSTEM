# interview_generator.py

from dotenv import load_dotenv
import os
import anthropic
from utils import safe_json_parse
import json

load_dotenv()
api_key = os.getenv("ANTHROPIC_API_KEY")

client = anthropic.Anthropic(api_key=api_key)


def generate_interview_questions(candidate_analysis, jd_analysis):

    prompt = f"""
You are an AI Interview Intelligence System.

STRICT OUTPUT RULES:
- Return ONLY valid JSON
- Use ONLY double quotes
- No markdown
- No backticks
- No extra text
- Response must start with {{ and end with }}

OBJECTIVE:
Generate a structured interview plan.

RULES:
- Each section must contain exactly 2 questions
- Keep each question under 120 characters
- Do not include line breaks inside questions
- Ensure JSON is complete and valid

INPUT:

CANDIDATE:
{json.dumps(candidate_analysis)}

JOB:
{json.dumps(jd_analysis)}

OUTPUT:

{{
  "validation_questions": [],
  "gap_questions": [],
  "depth_questions": [],
  "real_world_questions": []


  OBefore responding, verify:
- JSON is complete
- All brackets are properly closed
- No trailing commas
- No broken or incomplete sentences
}}
"""

    try:
        response = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=1200,
            messages=[{"role": "user", "content": prompt}]
        )

        output = response.content[0].text

        print("\n🔍 RAW INTERVIEW OUTPUT:\n", output)

        result = safe_json_parse(output)

        if result is None:
            return {}

        return result

    except Exception as e:
        print("❌ Interview generation failed:", e)
        return {}