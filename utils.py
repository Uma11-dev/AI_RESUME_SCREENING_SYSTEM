import json
import re

def safe_json_parse(text):
    text= re.sub(r"'''json|'''","", text).strip()
    try:
        return json.loads(text)
    except:
        pass

    # Extract JSON block
    match = re.search(r"\{.*\}", text, re.DOTALL)

    if not match:
        print("⚠️ No JSON found")
        print(text)
        return None

    json_text = match.group(0)

    # Fix newlines inside JSON
    json_text = json_text.replace("\n", " ")

# Remove trailing commas
    json_text = re.sub(r",\s*}", "}", json_text)
    json_text = re.sub(r",\s*]", "]", json_text)

# SAFE quote handling (do NOT overdo regex)
    json_text = json_text.replace('\"', '"')  # normalize

    try:
        return json.loads(json_text)
    except Exception as e:
        print("⚠️ JSON still invalid after cleaning:", e)
        print("CLEANED TEXT:", json_text)
        return None