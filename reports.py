from io import BytesIO
from html import escape
from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.graphics.shapes import Drawing, Rect, String
from analytics import fmt

font = "Helvetica"
for candidate in [
    "C:/Windows/Fonts/arial.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]:
    if Path(candidate).exists():
        pdfmetrics.registerFont(TTFont("LocalText", candidate))
        font = "LocalText"
        break


def pdf(report):
    stream = BytesIO()
    doc = SimpleDocTemplate(
        stream,
        pagesize=(595, 842),
        topMargin=68,
        bottomMargin=58,
        leftMargin=46,
        rightMargin=46,
        title="IntelliCore AI | Decision report",
    )
    blocks = []
    green = "#006b58"

    def text(s, size=11, color="#172d31", space=9):
        value = escape(str(s)).replace("\n", "<br/>")
        blocks.append(
            Paragraph(
                value,
                ParagraphStyle(
                    "p",
                    fontName=font,
                    fontSize=size,
                    leading=size * 1.42,
                    textColor=colors.HexColor(color),
                    spaceAfter=space,
                ),
            )
        )

    def frame(canvas, doc):
        canvas.saveState()
        canvas.setFillColor(colors.HexColor(green))
        canvas.setFont(font, 10)
        canvas.drawString(
            46, 800, "IntelliCore AI – Enterprise Knowledge and Decision Assistant"
        )
        canvas.setFont(font, 9)
        canvas.drawString(
            46,
            30,
            "Local report    /    Verify conclusions against the original files.",
        )
        canvas.drawRightString(545, 30, str(doc.page))
        canvas.restoreState()

    text("DECISION REPORT     /     " + report["created"] + " UTC", 9, green)
    text(report["question"], 20)
    text(report["answer"])
    if c := report.get("chart"):
        text(c["file"] + "   /   " + c["title"], 13, green)
        values = c["points"]
        if len(values) <= 12 and min(v["value"] for v in values) >= 0:
            g = Drawing(487, 25 * len(values) + 12)
            peak = max(x["value"] for x in values) or 1
            for i, x in enumerate(values):
                y = g.height - 25 * (i + 1)
                g.add(String(0, y, str(x["label"])[:16], fontName=font, fontSize=9))
                g.add(
                    Rect(
                        115,
                        y - 2,
                        245 * x["value"] / peak,
                        11,
                        fillColor=colors.HexColor(green),
                        strokeColor=None,
                    )
                )
                g.add(String(370, y, fmt(x["value"]), fontName=font, fontSize=9))
            blocks.append(g)
        else:
            data = [
                [
                    Paragraph(
                        escape(v["label"]),
                        ParagraphStyle("v", fontName=font, fontSize=9),
                    ),
                    fmt(v["value"]),
                ]
                for v in values
            ]
            blocks.append(
                Table(
                    data,
                    colWidths=[330, 150],
                    style=TableStyle(
                        [
                            (
                                "ROWBACKGROUNDS",
                                (0, 0),
                                (-1, -1),
                                [colors.HexColor("#ecf6f2"), colors.white],
                            )
                        ]
                    ),
                )
            )
        blocks.append(Spacer(1, 10))
        text("SQL   /   " + c["sql"] + "   " + str(c["params"]), 9)
        for calc in c.get("audit", []):
            text(calc["sql"] + "   " + str(calc["params"]), 9)
            text(
                ", ".join(p["label"] + " " + fmt(p["value"]) for p in calc["points"]), 9
            )
    for i, s in enumerate(report.get("references", []), 1):
        text(f"[{i}]  {s['name']}   /   Page {s['page']}", 12, green)
        text(s["text"], 10)
    text("Workflow    /    " + "   >   ".join(report["steps"]), 9, green)
    doc.build(blocks, onFirstPage=frame, onLaterPages=frame)
    return stream.getvalue()
