import base64
import io
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

FONT = "Helvetica"
for font in ("C:/Windows/Fonts/segoeui.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
    if Path(font).exists():
        pdfmetrics.registerFont(TTFont("Body", font))
        FONT = "Body"
        break


def report(d):
    stream = io.BytesIO()
    c = Canvas(stream, pagesize=(595, 842))
    c.setTitle("VoxGuard AI | Voice analysis")

    def label(x, y, value, size=10, color="#34435e", bold=False):
        c.setFillColor(HexColor(color))
        c.setFont("Helvetica-Bold" if bold else FONT, size)
        c.drawString(x, y, str(value))

    def page():
        c.setFillColor(HexColor("#0b1429"))
        c.rect(0, 764, 595, 78, fill=1, stroke=0)
        label(38, 794, "VoxGuard AI", 22, "#54e5ff", True)
        label(385, 797, "AUDIO ANALYSIS   /   " + str(c.getPageNumber()), 10, "#ffffff", True)
        label(38, 739, d["id"] + "   /   " + d["created"], 9)
        label(
            38,
            48,
            "Detection is probabilistic. Never use this result alone to accuse someone.",
            10,
            "#923854",
            True,
        )
        label(
            38,
            30,
            "Language, unseen generators, noise and compression can change the result. No clone attribution.",
            9,
        )

    def header(y):
        label(38, y, "WINDOW ESTIMATES", 11, "#273769", True)
        label(222, y, "CLASSIFICATION", 10, "#273769", True)
        label(477, y, "AI SCORE", 10, "#273769", True)

    page()
    name = d["filename"]
    while c.stringWidth(name, FONT, 11) > 480:
        name = name[:-4] + "..."
    label(38, 712, name, 11)
    label(
        38,
        689,
        f"{d['duration']} s    /    {d['rate']} Hz    /    {d['channels']} channel(s)    /    {d['size']} bytes    /    {d['elapsed']} s processing",
    )
    label(38, 648, d["prediction"], 21, "#15385e", True)
    m, q = d["model"], d["quality"]
    label(
        38,
        621,
        f"AI score   {format(d['score'], '.6f') if d['score'] is not None else 'N/A'}    /    "
        + ("Validation calibrated" if m["calibrated"] else "Uncalibrated model output")
        + "    /    "
        + m["name"]
        + " "
        + m["version"],
    )
    label(
        38,
        599,
        f"Speech   {q['speech']} s     /     Noise estimate   {q['noise']} dBFS     /     Clipping   {q['clipping']}%     /     RMS   {q['rms']} dBFS",
    )
    label(38, 579, ", ".join(q["issues"]) or m["message"] or "Passed initial signal checks", 9)
    label(38, 550, "WAVEFORM   /   TIME", 10, "#273769", True)
    c.setStrokeColor(HexColor("#008db4"))
    peaks = d["visual"]["peaks"]
    for i, v in enumerate(peaks):
        x = 38 + 518 * i / len(peaks)
        amp = 35 * v / max(0.001, max(peaks))
        c.line(x, 501 - amp, x, 501 + amp)
    label(38, 444, "MEL SPECTROGRAM   /   0 - 8 kHz", 10, "#273769", True)
    c.drawImage(ImageReader(io.BytesIO(base64.b64decode(d["visual"]["mel"]))), 38, 304, 518, 127)
    label(38, 288, "0 s")
    label(507, 288, str(d["duration"]) + " s")
    header(251)
    y = 230
    if not d["segments"]:
        label(38, y, "No scorable speech windows.")
    for s in d["segments"]:
        if y < 75:
            c.showPage()
            page()
            header(700)
            y = 675
        label(38, y, f"{s['start']:.2f} - {s['end']:.2f} s")
        label(222, y, s["prediction"])
        label(477, y, f"{s['score']:.6f}")
        y -= 19
    c.save()
    return stream.getvalue()
