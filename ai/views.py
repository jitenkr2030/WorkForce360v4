"""AI HR assistant views — now LLM-powered with rule-based fallback."""
import json
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import JsonResponse
from django.shortcuts import render
from django.views import View
from django.views.generic import TemplateView

from .engine import (
    answer_question, detect_attendance_anomalies,
    turnover_risk_indicators, detect_payroll_anomalies,
    generate_report_summary,
)
from .llm import (
    answer_question_llm, generate_job_description_llm,
    suggest_interview_questions_llm, draft_performance_review_llm,
)


class AIAssistantView(LoginRequiredMixin, TemplateView):
    template_name = "ai/index.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "AI HR Assistant"
        ctx["llm_enabled"] = True  # v3 — LLM now wired
        return ctx


class AskView(LoginRequiredMixin, View):
    """POST a question, get back an LLM-powered answer."""

    def post(self, request):
        question = request.POST.get("question", "")
        history_json = request.POST.get("history", "[]")
        try:
            history = json.loads(history_json)
        except Exception:
            history = []
        tenant = getattr(request, "tenant", None)
        result = answer_question_llm(question, conversation_history=history)
        return JsonResponse({
            "question": question,
            "answer": result["answer"],
            "source": result["source"],
        })


class GenerateJDView(LoginRequiredMixin, View):
    """Generate a job description from a title."""
    def post(self, request):
        title = request.POST.get("title", "")
        dept = request.POST.get("department", "")
        exp = request.POST.get("experience", "")
        skills = request.POST.get("skills", "")
        jd = generate_job_description_llm(title, dept, exp, skills)
        return JsonResponse({"title": title, "jd": jd})


class InterviewQuestionsView(LoginRequiredMixin, View):
    """Suggest interview questions for a role."""
    def post(self, request):
        role = request.POST.get("role", "")
        level = request.POST.get("level", "mid")
        questions = suggest_interview_questions_llm(role, level)
        return JsonResponse({"role": role, "questions": questions})


class DraftReviewView(LoginRequiredMixin, View):
    """Draft a performance review summary."""
    def post(self, request):
        emp = request.POST.get("employee_name", "")
        role = request.POST.get("role", "")
        strengths = request.POST.get("strengths", "")
        improvements = request.POST.get("improvements", "")
        draft = draft_performance_review_llm(emp, role, strengths, improvements)
        return JsonResponse({"draft": draft})


class AnomaliesView(LoginRequiredMixin, TemplateView):
    template_name = "ai/anomalies.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        tenant = self.request.tenant
        ctx.update({
            "page_title": "AI · Anomaly Detection",
            "attendance_anomalies": detect_attendance_anomalies(tenant) if tenant else [],
            "payroll_anomalies": detect_payroll_anomalies(tenant) if tenant else [],
            "turnover_risks": turnover_risk_indicators(tenant) if tenant else [],
        })
        return ctx


class ReportGeneratorView(LoginRequiredMixin, View):
    def post(self, request):
        report_type = request.POST.get("report_type", "headcount")
        tenant = getattr(request, "tenant", None)
        summary = generate_report_summary(tenant, report_type=report_type)
        return JsonResponse({"report_type": report_type, "summary": summary})


class ToolsView(LoginRequiredMixin, TemplateView):
    """LLM-powered recruitment & performance tools."""
    template_name = "ai/tools.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "AI · Recruitment & Performance Tools"
        return ctx
