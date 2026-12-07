"""
LLM-powered AI HR Assistant.

Uses z-ai-web-dev-sdk via the `z-ai chat` CLI for chat completions.
Falls back to the rule-based engine if the LLM call fails or no API key.
"""
import json
import subprocess
import shlex
from typing import Optional


# System prompt for the HR assistant
SYSTEM_PROMPT = """You are WorkForce 360's AI HR Assistant for an Indian workplace.
You help employees and HR managers with questions about:
- Leave policies (casual, sick, earned, maternity, paternity, compensatory)
- Statutory deductions (PF 12%, ESI 0.75%/3.25% up to ₹21k gross, Professional Tax state-wise, TDS new regime)
- Attendance rules (9:30-18:30, 8h day, 15min grace)
- Probation, transfer, resignation, exit processes
- Salary advances, reimbursements, expense claims
- WFH, overtime (1.5x hourly)
- Indian labour laws (Maternity Benefit Act 1961, Shops & Establishments, PF Act 1952)

Answer concisely (3-5 sentences). If asked for exact figures, give standard rates
but recommend verifying with HR for tenant-specific overrides. If asked about
employee-specific data (balances, payslips), say you don't have access to their
records and direct them to the employee portal.

Always be helpful, accurate, and professional. Cite the relevant law/act when applicable."""


def call_llm(messages: list, model: str = "glm-4.6", temperature: float = 0.3) -> Optional[str]:
    """
    Call z-ai chat completions via the CLI.

    messages: [{"role": "system"|"user"|"assistant", "content": "..."}]
    Returns the assistant's text response, or None on failure.
    """
    import os
    import tempfile
    try:
        # z-ai CLI takes --prompt for the user message and --system for system prompt
        # We merge system + history + user into a single prompt, with system as -s
        system_msgs = [m for m in messages if m["role"] == "system"]
        non_system = [m for m in messages if m["role"] != "system"]

        system_prompt = "\n\n".join(m["content"] for m in system_msgs) if system_msgs else None

        # Build conversation as a single prompt
        prompt_parts = []
        for m in non_system:
            if m["role"] == "user":
                prompt_parts.append(f"User: {m['content']}")
            elif m["role"] == "assistant":
                prompt_parts.append(f"Assistant: {m['content']}")
        prompt_parts.append("Assistant: ")  # cue the model
        prompt = "\n\n".join(prompt_parts)

        # Write to temp output file
        with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as tmp:
            output_path = tmp.name

        cmd = ["z-ai", "chat", "--prompt", prompt, "--output", output_path]
        if system_prompt:
            cmd.extend(["--system", system_prompt])

        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if result.returncode != 0:
            return None

        with open(output_path) as f:
            data = json.load(f)
        try:
            os.unlink(output_path)
        except Exception:
            pass
        return data.get("choices", [{}])[0].get("message", {}).get("content")
    except Exception as e:
        return None


def answer_question_llm(question: str, conversation_history: list = None) -> dict:
    """
    Answer an HR question using the LLM. Falls back to rule-based engine.

    Returns {"answer": str, "source": "llm"|"rule_based"|"error"}.
    """
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    if conversation_history:
        messages.extend(conversation_history[-6:])  # last 3 turns
    messages.append({"role": "user", "content": question})

    answer = call_llm(messages)
    if answer:
        return {"answer": answer, "source": "llm"}

    # Fallback to rule-based
    from ai.engine import answer_question
    rule_answer = answer_question(question)
    return {"answer": rule_answer, "source": "rule_based"}


def generate_job_description_llm(title: str, department: str = "",
                                  experience: str = "",
                                  skills: str = "") -> str:
    """Generate a JD using the LLM."""
    prompt = f"""Generate a professional job description for the following role:

Title: {title}
Department: {department or 'General'}
Experience required: {experience or 'As per industry standard'}
Key skills: {skills or 'To be specified'}

Format:
## Job Title
## About the Role
## Key Responsibilities (5-7 bullet points)
## Required Qualifications
## Preferred Qualifications
## What We Offer
"""
    answer = call_llm([{"role": "user", "content": prompt}], temperature=0.4)
    return answer or "Could not generate job description. Please try again."


def suggest_interview_questions_llm(role: str, level: str = "mid") -> list:
    """Generate interview questions for a role."""
    prompt = f"""Suggest 10 interview questions for the role of '{role}' at {level} level.
Include 3 technical, 3 behavioural, 2 situational, and 2 culture-fit questions.
Return as a JSON array of strings."""
    answer = call_llm([{"role": "user", "content": prompt}], temperature=0.5)
    if answer:
        try:
            # Try to extract JSON from the response
            start = answer.find("[")
            end = answer.rfind("]") + 1
            if start >= 0 and end > start:
                return json.loads(answer[start:end])
        except Exception:
            pass
    return [
        f"Tell me about your experience with {role}.",
        "Describe a challenging project you worked on.",
        "How do you handle tight deadlines?",
        "Walk me through your problem-solving approach.",
        "What interests you about this role?",
    ]


def draft_performance_review_llm(employee_name: str, role: str,
                                  strengths: str = "", improvements: str = "") -> str:
    """Draft a performance review summary."""
    prompt = f"""Draft a professional performance review summary for:
Employee: {employee_name}
Role: {role}
Known strengths: {strengths or 'To be assessed'}
Areas for improvement: {improvements or 'To be discussed'}

Structure:
1. Overall Summary (2-3 sentences)
2. Key Achievements
3. Areas of Strength
4. Development Areas
5. Goals for Next Review Cycle
Keep it constructive and actionable."""
    return call_llm([{"role": "user", "content": prompt}], temperature=0.5) or \
        "Could not draft performance review."
