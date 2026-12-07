import csv
import io
from datetime import date
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle


def generate_transactions_csv(transactions: list, currency: str = "USD") -> str:
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "ID",
        "Date",
        "Type",
        "Category",
        "Subcategory",
        f"Amount ({currency})",
        "Payment Method",
        "Description",
    ])
    for tx in transactions:
        writer.writerow([
            tx.id,
            tx.transaction_date.isoformat() if tx.transaction_date else "",
            tx.type.capitalize(),
            tx.category,
            tx.subcategory or "",
            f"{float(tx.amount):.2f}",
            tx.payment_method,
            tx.description or "",
        ])
    return output.getvalue()


def generate_analytics_pdf(
    user_name: str,
    currency: str,
    period_label: str,
    summary: dict,
    category_rows: list[dict],
    budget_rows: list[dict],
    transactions: list,
) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        leftMargin=0.6 * inch,
        rightMargin=0.6 * inch,
        topMargin=0.6 * inch,
        bottomMargin=0.6 * inch,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "SpendWiseTitle",
        parent=styles["Heading1"],
        fontSize=18,
        textColor=colors.HexColor("#11241B"),
        spaceAfter=6,
    )
    subtitle_style = ParagraphStyle(
        "SpendWiseSub",
        parent=styles["Normal"],
        fontSize=10,
        textColor=colors.HexColor("#37413D"),
        spaceAfter=14,
    )
    section_style = ParagraphStyle(
        "SpendWiseSection",
        parent=styles["Heading2"],
        fontSize=12,
        textColor=colors.HexColor("#11241B"),
        spaceBefore=12,
        spaceAfter=6,
    )

    elements = []
    elements.append(Paragraph("SpendWise Financial Report", title_style))
    elements.append(
        Paragraph(
            f"Prepared for: {user_name} | Period: {period_label} | Currency: {currency} | Generated: {date.today().isoformat()}",
            subtitle_style,
        )
    )

    # Summary Table
    elements.append(Paragraph("Executive Summary", section_style))
    summary_data = [
        ["Metric", "Value"],
        ["Total Income", f"{currency} {summary.get('total_income', 0):,.2f}"],
        ["Total Expenses", f"{currency} {summary.get('total_expense', 0):,.2f}"],
        ["Net Savings", f"{currency} {summary.get('net_savings', 0):,.2f}"],
        ["Savings Rate", f"{summary.get('savings_rate', 0):.1f}%"],
        ["Total Transactions", str(summary.get("transaction_count", 0))],
    ]
    summary_table = Table(summary_data, colWidths=[3.2 * inch, 3.8 * inch])
    summary_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#11241B")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#F3ECE1")),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#F5EFE6")),
            ("TEXTCOLOR", (0, 1), (-1, -1), colors.HexColor("#141716")),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#C5A059")),
            ("PADDING", (0, 0), (-1, -1), 6),
        ])
    )
    elements.append(summary_table)

    # Category Breakdown
    if category_rows:
        elements.append(Paragraph("Expense Category Breakdown", section_style))
        cat_data = [["Category", f"Amount ({currency})", "Share (%)"]]
        for row in category_rows[:12]:
            cat_data.append([
                row["category"],
                f"{row['amount']:,.2f}",
                f"{row['share_pct']:.1f}%",
            ])
        cat_table = Table(cat_data, colWidths=[3.0 * inch, 2.2 * inch, 1.8 * inch])
        cat_table.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#163024")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#F3ECE1")),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#EDE4D3")),
                ("TEXTCOLOR", (0, 1), (-1, -1), colors.HexColor("#141716")),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#81B29A")),
                ("PADDING", (0, 0), (-1, -1), 5),
            ])
        )
        elements.append(cat_table)

    # Budget Performance
    if budget_rows:
        elements.append(Paragraph("Budget Performance", section_style))
        bud_data = [["Category", f"Limit ({currency})", f"Spent ({currency})", "Utilization"]]
        for b in budget_rows:
            bud_data.append([
                b["category"],
                f"{b['limit_amount']:,.2f}",
                f"{b['spent_amount']:,.2f}",
                f"{b['utilization_pct']:.1f}%",
            ])
        bud_table = Table(bud_data, colWidths=[2.4 * inch, 1.6 * inch, 1.6 * inch, 1.4 * inch])
        bud_table.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#163024")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#F3ECE1")),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#F5EFE6")),
                ("TEXTCOLOR", (0, 1), (-1, -1), colors.HexColor("#141716")),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#C5A059")),
                ("PADDING", (0, 0), (-1, -1), 5),
            ])
        )
        elements.append(bud_table)

    # Recent Transactions Ledger
    if transactions:
        elements.append(Paragraph(f"Transactions Ledger (Top {min(len(transactions), 40)})", section_style))
        tx_data = [["Date", "Type", "Category", "Method", f"Amount ({currency})"]]
        for tx in transactions[:40]:
            tx_data.append([
                tx.transaction_date.isoformat() if tx.transaction_date else "",
                tx.type.capitalize(),
                tx.category[:22],
                tx.payment_method[:16],
                f"{float(tx.amount):,.2f}",
            ])
        tx_table = Table(tx_data, colWidths=[1.1 * inch, 0.9 * inch, 2.0 * inch, 1.5 * inch, 1.5 * inch])
        tx_table.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#11241B")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#F3ECE1")),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#F5EFE6")),
                ("TEXTCOLOR", (0, 1), (-1, -1), colors.HexColor("#141716")),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#81B29A")),
                ("PADDING", (0, 0), (-1, -1), 4),
            ])
        )
        elements.append(tx_table)

    doc.build(elements)
    buffer.seek(0)
    return buffer.read()
