"""Rebuild the fictional training files. Never uses private data."""

from pathlib import Path
import csv
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.utils import simpleSplit
from openpyxl import Workbook

ROOT = Path(__file__).parent / "samples"
SALES = "Branch sales.csv"
NOTES = "Operating review.pdf"


def make():
    rows = [["Month", "Quarter", "Region", "Revenue", "Cost", "Orders"]]
    for index, values in enumerate(
        [
            [80, 45, 60, 55],
            [95, 50, 65, 60],
            [110, 65, 80, 75],
            [85, 50, 70, 65],
            [78, 55, 60, 67],
            [62, 63, 67, 70],
        ]
    ):
        for i, value in enumerate(values):
            rows.append(
                [
                    f"2026-{index+1:02}",
                    "Q1" if index < 3 else "Q2",
                    ["South", "North", "West", "East"][i],
                    value * 1000,
                    value * (620 + 35 * i),
                    value * 4 + i,
                ]
            )
    with (ROOT / SALES).open("w", newline="") as f:
        csv.writer(f).writerows(rows)
    w = Workbook()
    for row in rows:
        w.active.append(row)
    w.active.title = "Sales"
    w.save(ROOT / "Sales workbook.xlsx")
    c = Canvas(str(ROOT / NOTES), pagesize=(595, 842))
    c.setTitle("Operating review | Fictional example")
    for i, (title, lead, details) in enumerate(
        [
            (
                "South region supply",
                "Two delayed shipments left the Bengaluru branch short of stock in June. The South team reported missed orders during the stockout.",
                "The team recommends keeping a two-week stock buffer. The impact on quarterly revenue has not been measured.",
            ),
            (
                "North region renewals",
                "The North team renewed two distribution agreements in June. The team will review delivery performance in July.",
                "Partnership counts alone cannot establish how much revenue each agreement generated.",
            ),
            (
                "Travel and claims",
                "Employees must submit travel receipts within 14 days of returning. A manager must approve claims above INR 5,000.",
                "The finance desk reviews approved claims every Friday.",
            ),
            (
                "Annual leave",
                "Full-time employees receive 18 days of paid annual leave each calendar year. Requests go to the team lead.",
                "Unused leave can be carried over for up to five days.",
            ),
        ],
        1,
    ):
        c.setFillColorRGB(0.02, 0.28, 0.27)
        c.rect(0, 680, 595, 162, fill=1, stroke=0)
        c.setFillColorRGB(0.68, 0.96, 0.77)
        c.setFont("Helvetica-Bold", 11)
        c.drawString(45, 786, "FIELDWORK   /   OPERATING REVIEW      +      H1 2026")
        c.setFillColorRGB(1, 1, 1)
        c.setFont("Helvetica-Bold", 27)
        c.drawString(45, 720, title)
        y = 616
        for label, paragraph in [("Briefing", lead), ("Notes", details)]:
            c.setFillColorRGB(0.02, 0.38, 0.34)
            c.setFont("Helvetica-Bold", 14)
            c.drawString(45, y, label)
            y -= 35
            c.setFillColorRGB(0.1, 0.18, 0.21)
            c.setFont("Helvetica", 15)
            for line in simpleSplit(paragraph, "Helvetica", 15, 490):
                c.drawString(45, y, line)
                y -= 24
            y -= 42
        c.setFont("Helvetica", 11)
        c.drawString(45, 55, "Fictional training material     /     IntelliCore AI")
        c.drawRightString(545, 55, f"{i}   /   4")
        c.showPage()
    c.save()


if __name__ == "__main__":
    make()
