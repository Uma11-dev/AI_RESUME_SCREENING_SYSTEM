🧠 AI Resume Screening System

Context-Aware, Bias-Aware Hiring Intelligence Engine

---

🚀 Overview

Traditional Applicant Tracking Systems (ATS) rely heavily on keyword matching, which often leads to missing strong candidates who demonstrate real capability through projects and practical experience.

This project presents an LLM-powered resume screening system that evaluates candidates based on:

•⁠  ⁠Contextual understanding
•⁠  ⁠Evidence-based reasoning
•⁠  ⁠Skill depth and project complexity
•⁠  ⁠Growth potential

---

❗ Problem

Most hiring systems today:

•⁠  ⁠❌ Depend on keyword matching
•⁠  ⁠❌ Ignore real project experience
•⁠  ⁠❌ Introduce bias through surface-level signals
•⁠  ⁠❌ Miss high-potential candidates

---

💡 Solution

This system leverages Large Language Models (LLMs) to:

•⁠  ⁠✅ Analyze resumes beyond keywords
•⁠  ⁠✅ Understand project depth and real-world impact
•⁠  ⁠✅ Identify strengths, gaps, and growth signals
•⁠  ⁠✅ Match candidates based on capability and potential
•⁠  ⁠✅ Generate adaptive, candidate-specific interview questions

---

🏗️ System Architecture

Resume → LLM Analysis → JD Analysis → Matcher → Interview Generator → Output

---

⚙️ Features

🔹 Resume Intelligence Engine

•⁠  ⁠Extracts applied skills, not just listed keywords
•⁠  ⁠Evaluates project complexity and real-world relevance
•⁠  ⁠Identifies strengths, gaps, and learning potential

---

🔹 Job Description Analyzer

•⁠  ⁠Understands job requirements semantically
•⁠  ⁠Removes dependency on static skill dictionaries

---

🔹 Intelligent Matcher

•⁠  ⁠Evaluates candidate-job alignment based on:
  - Capability
  - Evidence
  - Gap severity
  - Potential

---

🔹 Adaptive Interview Generator

•⁠  ⁠Generates personalized interview questions
•⁠  ⁠Focuses on:
  - Strength validation
  - Gap exploration
  - Depth of understanding
  - Real-world application

---

🔹 Robust Output Handling

•⁠  ⁠Implements safe JSON parsing
•⁠  ⁠Handles inconsistent LLM outputs
•⁠  ⁠Prevents system failure due to malformed responses

---

🧠 Key Concepts

•⁠  ⁠Prompt Engineering
•⁠  ⁠LLM Integration
•⁠  ⁠Context-Based Evaluation
•⁠  ⁠Bias-Aware AI Systems
•⁠  ⁠Structured Output Handling
•⁠  ⁠Error Handling in AI Systems

---

🛠️ Tech Stack

•⁠  ⁠Language: Python
•⁠  ⁠LLM: Anthropic Claude API
•⁠  ⁠Libraries: json, regex, dotenv
•⁠  ⁠Tools: Git, GitHub

---

📦 Project Structure

AI_RESUME_SCREENING/
│
├── llm_analyzer.py
├── matcher.py
├── interview_generator.py
├── utils.py
├── parser.py
├── requirements.txt
├── README.md
└── assets/
     └── output.png

---

▶️ How to Run

# Clone the repository
git clone https://github.com/yourusername/ai-resume-screening.git

# Navigate to project folder
cd ai-resume-screening

# Install dependencies
pip install -r requirements.txt

# Run the project
python parser.py

---

📊 Demo Output

"System Output" (./assets/output.png)

---

🌿 What Makes This Different

Unlike traditional ATS systems, this project:

•⁠  ⁠Understands what candidates have actually done
•⁠  ⁠Evaluates potential, not just experience
•⁠  ⁠Enables fairer and more meaningful hiring decisions

---

🚀 Future Improvements

•⁠  ⁠Streamlit-based UI for interactive usage
•⁠  ⁠GitHub project analysis integration
•⁠  ⁠HR dashboard for insights
•⁠  ⁠Candidate feedback loop

---

🤝 Contributing

Contributions are welcome. Feel free to fork and improve the system.

---

📬 Contact

•⁠  ⁠LinkedIn: [Add your profile link]
•⁠  ⁠Email: [your email]

---

✨ Built to make hiring more intelligent, fair, and human-aware.