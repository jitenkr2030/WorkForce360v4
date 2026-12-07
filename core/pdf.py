"""
PDF export utilities using reportlab.

Generates:
- Payslip PDF
- Report PDF (any report with rows + columns)
- Invoice PDF
"""
import io
import datetime as dt
from decimal import Decimal

from django.http import HttpResponse

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch, mm
from reportlab.platypus import (
    SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer,
    PageBreak,
)
from reportlab.lib.enums import TA_RIGHT, TA_CENTER, TA_LEFT


def _styles():
    ss = getSampleStyleSheet()
    ss.add(ParagraphStyle(name="Title2", parent=ss["Title"], fontSize=18, textColor=colors.HexColor("#1f3a8a")))
    ss.add(ParagraphStyle(name="Sub", parent=ss["Normal"], fontSize=10, textColor=colors.HexColor("#6b7280")))
    ss.add(ParagraphStyle(name="Amt", parent=ss["Normal"], fontSize=10, alignment=TA_RIGHT))
    return ss


def render_pdf(filename, story_builder):
    """Render a PDF from a callable that takes a styles object and returns a list of flowables."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=15*mm, rightMargin=15*mm,
                            topMargin=15*mm, bottomMargin=15*mm)
    ss = _styles()
    story = story_builder(ss)
    doc.build(story)
    buf.seek(0)
    resp = HttpResponse(buf, content_type="application/pdf")
    resp["Content-Disposition"] = f'attachment; filename="{filename}"'
    return resp


def export_payslip_pdf(payslip):
    """Generate a printable PDF payslip."""
    def build(ss):
        story = []
        story.append(Paragraph(f"{payslip.tenant.name}", ss["Title2"]))
        story.append(Paragraph(f"Payslip · {payslip.pay_period_end.strftime('%B %Y')}", ss["Sub"]))
        story.append(Spacer(1, 12))

        # Employee info table
        info = [
            ["Employee", payslip.employee.full_name, "Code", payslip.employee.employee_code],
            ["Designation", payslip.employee.designation.name or "—", "Department", payslip.employee.department.name or "—"],
            ["Pay Period", f"{payslip.pay_period_start} to {payslip.pay_period_end}", "Payslip No.", payslip.payslip_no],
            ["Bank", payslip.employee.bank_name or "—", "Account", payslip.employee.bank_account_number or "—"],
        ]
        t = Table(info, colWidths=[80, 140, 80, 140])
        t.setStyle(TableStyle([
            ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#f3f4f6")),
            ("BACKGROUND", (2, 0), (2, -1), colors.HexColor("#f3f4f6")),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#d1d5db")),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(t)
        story.append(Spacer(1, 16))

        components = payslip.components or {}
        earnings = [(v["label"], v["amount"]) for v in components.values() if v.get("type") == "earning"]
        deductions = [(v["label"], v["amount"]) for v in components.values() if v.get("type") == "deduction"]

        # Earnings and deductions side by side
        def col(items, header):
            rows = [[header, "Amount"]] + [
                [label, f"₹{amount:,.2f}"] for label, amount in items
            ] + [["Total", f"₹{sum(a for _, a in items):,.2f}"]]
            return rows

        earn_rows = col(earnings, "Earnings")
        ded_rows = col(deductions, "Deductions")

        # Pad shorter table
        while len(ded_rows) < len(earn_rows):
            ded_rows.append(["", ""])

        combined = []
        for e, d in zip(earn_rows, ded_rows):
            combined.append(e + ["  "] + d)
        t2 = Table(combined, colWidths=[120, 70, 20, 120, 70])
        t2.setStyle(TableStyle([
            ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("BACKGROUND", (0, 0), (1, 0), colors.HexColor("#1f3a8a")),
            ("BACKGROUND", (3, 0), (4, 0), colors.HexColor("#1f3a8a")),
            ("TEXTCOLOR", (0, 0), (1, 0), colors.white),
            ("TEXTCOLOR", (3, 0), (4, 0), colors.white),
            ("BACKGROUND", (0, -1), (1, -1), colors.HexColor("#e0e7ff")),
            ("BACKGROUND", (3, -1), (4, -1), colors.HexColor("#e0e7ff")),
            ("FONTNAME", (0, -1), (1, -1), "Helvetica-Bold"),
            ("FONTNAME", (3, -1), (4, -1), "Helvetica-Bold"),
            ("ALIGN", (1, 0), (1, -1), "RIGHT"),
            ("ALIGN", (4, 0), (4, -1), "RIGHT"),
            ("GRID", (0, 0), (1, -1), 0.4, colors.HexColor("#d1d5db")),
            ("GRID", (3, 0), (4, -1), 0.4, colors.HexColor("#d1d5db")),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(t2)
        story.append(Spacer(1, 16))

        # Net pay
        net_rows = [[
            "Gross Earnings", f"₹{payslip.gross_earnings:,.2f}",
            "Total Deductions", f"₹{payslip.total_deductions:,.2f}",
        ], [
            "Reimbursements", f"₹{payslip.reimbursements:,.2f}",
            "Bonus", f"₹{payslip.bonus:,.2f}",
        ], [
            Paragraph("<b>NET PAY</b>", ss["Normal"]),
            Paragraph(f"<b>₹{payslip.net_pay:,.2f}</b>", ss["Amt"]),
            "", "",
        ]]
        t3 = Table(net_rows, colWidths=[100, 90, 100, 90])
        t3.setStyle(TableStyle([
            ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
            ("FONTSIZE", (0, 0), (-1, -1), 10),
            ("ALIGN", (1, 0), (1, -1), "RIGHT"),
            ("ALIGN", (3, 0), (3, -1), "RIGHT"),
            ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#dcfce7")),
            ("FONTSIZE", (0, -1), (-1, -1), 12),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#d1d5db")),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ]))
        story.append(t3)
        story.append(Spacer(1, 24))
        story.append(Paragraph(
            "This is a computer-generated payslip. Statutory calculations are estimates based on standard Indian rates. "
            "Please consult a CA for final tax liability.",
            ss["Sub"],
        ))
        return story
    return render_pdf(f"payslip_{payslip.payslip_no}.pdf", build)


def export_report_pdf(report_name, columns, rows, extras=None):
    """Export any report as PDF."""
    def build(ss):
        story = []
        story.append(Paragraph(report_name, ss["Title2"]))
        story.append(Paragraph(f"Generated on {dt.datetime.now():%d %B %Y, %H:%M}", ss["Sub"]))
        story.append(Spacer(1, 12))

        if extras:
            for k, v in extras.items():
                if isinstance(v, (int, float, Decimal, str)) and k not in ("by_status","by_branch","by_type","jobs_by_status"):
                    story.append(Paragraph(f"<b>{k.replace('_',' ').title()}:</b> {v}", ss["Normal"]))
            story.append(Spacer(1, 12))

        if rows:
            header = [label for _, label in columns]
            table_data = [header]
            for row in rows:
                table_data.append([str(row.get(attr, "")) for attr, _ in columns])

            t = Table(table_data, repeatRows=1)
            t.setStyle(TableStyle([
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f3a8a")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#d1d5db")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f9fafb")]),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]))
            story.append(t)
        else:
            story.append(Paragraph("No data available.", ss["Normal"]))

        return story
    filename = report_name.lower().replace(" ", "_") + ".pdf"
    return render_pdf(filename, build)


def export_invoice_pdf(invoice):
    """Generate a PDF invoice."""
    def build(ss):
        story = []
        story.append(Paragraph(f"{invoice.tenant.name}", ss["Title2"]))
        story.append(Paragraph(f"GST Invoice · {invoice.invoice_no}", ss["Sub"]))
        story.append(Spacer(1, 12))

        info = [
            ["Bill To", invoice.tenant.name, "Invoice No.", invoice.invoice_no],
            ["", invoice.tenant.address, "Issued", str(invoice.issued_at)],
            ["", invoice.tenant.contact_email, "Due", str(invoice.due_at)],
            ["GST", invoice.gst_number or "—", "Status", invoice.status.title()],
        ]
        t = Table(info, colWidths=[80, 200, 80, 120])
        t.setStyle(TableStyle([
            ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#d1d5db")),
            ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#f3f4f6")),
            ("BACKGROUND", (2, 0), (2, -1), colors.HexColor("#f3f4f6")),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(t)
        story.append(Spacer(1, 16))

        line_items = [
            ["Description", "Amount (₹)"],
            ["Subscription — Monthly", f"{invoice.amount:,.2f}"],
            ["GST 18%", f"{invoice.tax:,.2f}"],
            ["Total", f"{invoice.total:,.2f}"],
        ]
        t2 = Table(line_items, colWidths=[300, 120])
        t2.setStyle(TableStyle([
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f3a8a")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#e0e7ff")),
            ("FONTSIZE", (0, 0), (-1, -1), 10),
            ("ALIGN", (1, 0), (1, -1), "RIGHT"),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#d1d5db")),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ]))
        story.append(t2)
        return story
    return render_pdf(f"invoice_{invoice.invoice_no}.pdf", build)
