"""
report.py — Automated PDF monitoring report (RBQM)

Assembles:
  - Cover page with trial metadata
  - QTL status table
  - KRI breach summary table
  - KRI heatmap figure
  - QTL gauge figure
  - SPC charts for at-risk sites
  - Narrative alerts
"""

import os
import datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    Image, PageBreak, HRFlowable,
)
from reportlab.lib.enums import TA_CENTER, TA_LEFT

OUTPUT_DIR = "outputs"
STATUS_COLORS = {
    "RED":    colors.Color(0.84, 0.19, 0.15),
    "AMBER":  colors.Color(0.96, 0.65, 0.14),
    "OK":     colors.Color(0.18, 0.59, 0.18),
    "ACTION": colors.Color(0.84, 0.19, 0.15),
    "LIMIT":  colors.Color(0.96, 0.65, 0.14),
}


def _cell_color(status: str):
    return STATUS_COLORS.get(status, colors.white)


def build_pdf(
    kri_status_df,
    breach_summary_df,
    qtl_df,
    figures: dict,
    at_risk_sites: list,
    path: str = None,
) -> str:
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    path = path or os.path.join(OUTPUT_DIR, "rbqm_monitoring_report.pdf")

    doc = SimpleDocTemplate(
        path, pagesize=A4,
        leftMargin=2*cm, rightMargin=2*cm,
        topMargin=2*cm, bottomMargin=2*cm,
    )
    styles = getSampleStyleSheet()
    title_style  = ParagraphStyle("Title2",  parent=styles["Title"],  fontSize=18, spaceAfter=6)
    h1_style     = ParagraphStyle("H1",      parent=styles["Heading1"], fontSize=13, spaceAfter=4)
    h2_style     = ParagraphStyle("H2",      parent=styles["Heading2"], fontSize=11, spaceAfter=3)
    body_style   = ParagraphStyle("Body",    parent=styles["Normal"],  fontSize=9,  spaceAfter=4)
    alert_style  = ParagraphStyle("Alert",   parent=styles["Normal"],  fontSize=9,
                                  textColor=colors.Color(0.6, 0, 0), spaceAfter=4)

    story = []
    today = datetime.date.today().strftime("%d %b %Y")

    # ---- Cover ----
    story.append(Spacer(1, 1*cm))
    story.append(Paragraph("RISK-BASED QUALITY MANAGEMENT", title_style))
    story.append(Paragraph("Site Monitoring Report", styles["Heading2"]))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.grey))
    story.append(Spacer(1, 0.3*cm))
    story.append(Paragraph(f"<b>Protocol:</b> DRUG-A-Ph3-001 &nbsp;&nbsp; <b>Report Date:</b> {today}", body_style))
    story.append(Paragraph(f"<b>Monitoring Period:</b> Week 1 – Week 24 &nbsp;&nbsp; <b>Sites:</b> 20 &nbsp;&nbsp; <b>Subjects:</b> {breach_summary_df['ENROLLED'].sum()}", body_style))
    story.append(Paragraph("<b>Framework:</b> ICH E6(R3) Risk-Based Approach", body_style))
    story.append(Spacer(1, 0.5*cm))

    # Alert box
    n_red_sites = (breach_summary_df["OVERALL"] == "RED").sum()
    n_amb_sites = (breach_summary_df["OVERALL"] == "AMBER").sum()
    story.append(Paragraph(
        f"⚠ <b>ALERT:</b> {n_red_sites} site(s) at RED risk level. {n_amb_sites} site(s) at AMBER risk level. "
        "Immediate review recommended for RED sites.",
        alert_style,
    ))
    story.append(PageBreak())

    # ---- QTL Section ----
    story.append(Paragraph("1. Quality Tolerance Limits (Trial Level)", h1_style))
    story.append(Paragraph(
        "QTLs represent pre-specified thresholds for trial-critical quality metrics. "
        "Breaches at ACTION level require protocol deviation management escalation.",
        body_style,
    ))

    qtl_table_data = [["QTL Metric", "Observed", "Limit Threshold", "Action Threshold", "Status"]]
    for _, row in qtl_df.iterrows():
        status = row["Status"]
        qtl_table_data.append([
            row["Label"], row["Observed_Pct"], row["Limit"], row["Action"], status
        ])

    qtl_table = Table(qtl_table_data, colWidths=[5*cm, 2.5*cm, 3*cm, 3*cm, 2.5*cm])
    qtl_style = TableStyle([
        ("BACKGROUND",  (0, 0), (-1, 0), colors.HexColor("#2c3e50")),
        ("TEXTCOLOR",   (0, 0), (-1, 0), colors.white),
        ("FONTNAME",    (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE",    (0, 0), (-1, -1), 9),
        ("ALIGN",       (1, 0), (-1, -1), "CENTER"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f7f7f7")]),
        ("GRID",        (0, 0), (-1, -1), 0.5, colors.grey),
        ("VALIGN",      (0, 0), (-1, -1), "MIDDLE"),
    ])
    for i, (_, row) in enumerate(qtl_df.iterrows(), start=1):
        c = _cell_color(row["Status"])
        qtl_style.add("BACKGROUND", (4, i), (4, i), c)
        qtl_style.add("TEXTCOLOR",  (4, i), (4, i), colors.white)
        qtl_style.add("FONTNAME",   (4, i), (4, i), "Helvetica-Bold")
    qtl_table.setStyle(qtl_style)
    story.append(qtl_table)
    story.append(Spacer(1, 0.4*cm))

    if "qtl_gauges" in figures and os.path.exists(figures["qtl_gauges"]):
        story.append(Image(figures["qtl_gauges"], width=16*cm, height=5*cm))
    story.append(PageBreak())

    # ---- KRI Section ----
    story.append(Paragraph("2. Key Risk Indicators (Site Level)", h1_style))
    story.append(Paragraph(
        "KRIs are evaluated at the latest snapshot (Week 24). "
        "Sites with ≥2 RED KRIs or ≥3 AMBER KRIs are escalated for targeted on-site verification.",
        body_style,
    ))

    if "kri_heatmap" in figures and os.path.exists(figures["kri_heatmap"]):
        story.append(Image(figures["kri_heatmap"], width=16*cm, height=10*cm))
        story.append(Spacer(1, 0.3*cm))

    # Breach summary table
    story.append(Paragraph("2.1 Site Risk Score Summary", h2_style))
    breach_cols = ["SITEID", "REGION", "ENROLLED", "N_RED", "N_AMBER", "RISK_SCORE", "OVERALL"]
    breach_data = [breach_cols] + breach_summary_df[breach_cols].values.tolist()
    breach_table = Table(breach_data, colWidths=[2.5*cm, 2*cm, 2.2*cm, 1.8*cm, 2*cm, 2.5*cm, 2.5*cm])
    b_style = TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2c3e50")),
        ("TEXTCOLOR",  (0, 0), (-1, 0), colors.white),
        ("FONTNAME",   (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE",   (0, 0), (-1, -1), 8),
        ("ALIGN",      (2, 0), (-1, -1), "CENTER"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f7f7f7")]),
        ("GRID",       (0, 0), (-1, -1), 0.4, colors.grey),
    ])
    for i, (_, row) in enumerate(breach_summary_df.iterrows(), start=1):
        c = _cell_color(row["OVERALL"])
        b_style.add("BACKGROUND", (6, i), (6, i), c)
        b_style.add("TEXTCOLOR",  (6, i), (6, i), colors.white)
        b_style.add("FONTNAME",   (6, i), (6, i), "Helvetica-Bold")
    breach_table.setStyle(b_style)
    story.append(breach_table)
    story.append(PageBreak())

    # ---- SPC Section ----
    story.append(Paragraph("3. Statistical Process Control — At-Risk Sites", h1_style))
    story.append(Paragraph(
        "I-MR control charts show protocol deviation rate trends for sites flagged at RED overall risk. "
        "Points beyond ±3σ control limits indicate special-cause variation requiring investigation.",
        body_style,
    ))

    for site in at_risk_sites:
        key = f"spc_{site}"
        if key in figures and os.path.exists(figures[key]):
            story.append(Paragraph(f"Site: {site}", h2_style))
            story.append(Image(figures[key], width=15*cm, height=4.5*cm))
            story.append(Spacer(1, 0.3*cm))

    story.append(PageBreak())

    # ---- Narrative ----
    story.append(Paragraph("4. Monitoring Alerts & Recommendations", h1_style))
    red_sites = breach_summary_df[breach_summary_df["OVERALL"] == "RED"]["SITEID"].tolist()
    amb_sites = breach_summary_df[breach_summary_df["OVERALL"] == "AMBER"]["SITEID"].tolist()

    if red_sites:
        story.append(Paragraph(
            f"<b>RED Sites ({', '.join(red_sites)}):</b> Immediate targeted on-site visit required. "
            "Review source data verification, protocol deviation logs, and AE reporting completeness. "
            "Consider site retraining or additional monitoring visits per Risk Management Plan.",
            alert_style,
        ))
    if amb_sites:
        story.append(Paragraph(
            f"<b>AMBER Sites ({', '.join(amb_sites[:5])}{'...' if len(amb_sites) > 5 else ''}):</b> "
            "Enhanced remote monitoring. Request site CAPAs within 14 days. Re-evaluate at next scheduled data review.",
            body_style,
        ))

    qtl_breach = qtl_df[qtl_df["Status"] != "OK"]
    if not qtl_breach.empty:
        for _, row in qtl_breach.iterrows():
            story.append(Paragraph(
                f"<b>QTL Breach — {row['Label']} [{row['Status']}]:</b> Observed {row['Observed_Pct']} "
                f"vs action threshold {row['Action']}. Notify Data Safety Monitoring Board (DSMB). "
                "Assess need for protocol amendment.",
                alert_style if row["Status"] == "ACTION" else body_style,
            ))

    story.append(Spacer(1, 0.5*cm))
    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.grey))
    story.append(Paragraph(
        f"Report generated automatically by rbqm-clinical-trials pipeline v1.0 | {today} | "
        "Confidential — For Internal Use Only",
        ParagraphStyle("Footer", parent=styles["Normal"], fontSize=7, textColor=colors.grey),
    ))

    doc.build(story)
    return path
