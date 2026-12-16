#!/usr/bin/env python3
"""Make one-page opt-out letters and one merged PDF for a mail service.

Usage:
    python3 make_letters.py letters.json OUTPUT_FOLDER

Needs: python3 -m pip install "reportlab>=4,<6" "pypdf>=4,<7"

letters.json looks like letters.example.json. Every letter comes out as
exactly one page, with the recipient's address in the same spot on every
page, so a print-and-mail service such as LetterStream can read the
addresses from one combined PDF and split it into one piece per page.
"""
import json, os, re, sys
from reportlab.lib.pagesizes import letter as LETTER
from reportlab.lib.units import inch
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfgen import canvas
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.platypus import Paragraph, Frame
from pypdf import PdfReader, PdfWriter

PRICE_PER_LETTER = 1.27  # LetterStream's listed price for a 1-page B/W First-Class letter. Check before quoting.

# Address block: the window spot most mail services look in.
# Left edge 78pt (about 1.08in). Lines are 16pt apart and the last line's top
# sits 202.6pt from the top of the page (about 2.8in). Keep every line under
# 280pt from the left edge (about 3.9in). Nothing else goes in this box.
ADDR_X, ADDR_LAST_TOP, ADDR_STEP, ADDR_MAX_X = 78, 202.6, 16, 280

STYLE = ParagraphStyle("body", fontName="Helvetica", fontSize=11, leading=15, spaceAfter=10)


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def bodies(cfg):
    addr = cfg["household_address_one_line"]
    names = cfg["household_names"]
    privacy = ("If a privacy law where I live gives me the right to opt out of the sale or sharing of "
               "personal information, please treat this letter as that request.")
    house = [
        "To whom it may concern,",
        f"Please remove our address, {addr}, from all of your postal marketing and advertising mailing "
        f"lists, and stop sending promotional mail, catalogs, coupons and offers there. This applies to "
        f"mail addressed to {names}.",
        "Please also do not sell, rent or share our names or address with other companies for marketing "
        "purposes. " + privacy,
        "Thank you for taking care of this.",
    ]
    org = [
        "To whom it may concern,",
        f"Please stop sending fundraising appeals, donation requests, solicitations, newsletters, catalogs "
        f"and other promotional mail to our address, {addr}. This applies to mail addressed to {names}.",
        "If we hold a membership or account with you, please send only essential account notices, such "
        "as a renewal notice, and nothing else. Please do not sell, rent, trade or exchange our names or "
        "address with any other organization. " + privacy,
        "Thank you for taking care of this.",
    ]
    credit = house[:3] + [
        "This includes prescreened and preapproved credit and loan offers. Please add our names and "
        "address to your internal do-not-solicit list for all marketing by mail.",
        "Thank you for taking care of this.",
    ]

    def former(who):
        return [
            "To whom it may concern,",
            f"You have been sending mail addressed to {who} to {addr}. {who} is not at this address. "
            f"Please update your records and stop sending mail for {who} to this address.",
            f"Please also remove this address from your marketing mailing lists, including mail addressed "
            f"to {names}, and do not sell, rent or share it for marketing purposes.",
            "Thank you for taking care of this.",
        ]

    subjects = {
        "house": "Re: Please remove our address from your postal mailing lists",
        "org": "Re: Please stop solicitations and promotional mail to our address",
        "credit": "Re: Please remove our address from your postal mailing lists",
    }
    return house, org, credit, former, subjects


def draw(c, cfg, to, subject, body):
    W, H = LETTER
    y = H - 0.6 * inch
    c.setFont("Helvetica", 11)
    for line in cfg["return_address"]:
        c.drawString(0.6 * inch, y, line)
        y -= 14
    n = len(to)
    for i, line in enumerate(to):
        top = ADDR_LAST_TOP - ADDR_STEP * (n - 1 - i)
        c.drawString(ADDR_X, H - (top + 9.0), line)
    c.drawString(1.0 * inch, H - 3.45 * inch, cfg["date"])
    c.setFont("Helvetica-Bold", 11)
    c.drawString(1.0 * inch, H - 3.85 * inch, subject)
    paras = [Paragraph(esc(t), STYLE) for t in body]
    paras += [Paragraph("Sincerely,", STYLE),
              Paragraph(esc(cfg["signer_name"]) + "<br/>" + esc(cfg.get("signer_note", "")), STYLE)]
    frame = Frame(1.0 * inch, 0.8 * inch, W - 2.0 * inch, H - 4.1 * inch - 0.8 * inch,
                  leftPadding=0, rightPadding=0, topPadding=0, showBoundary=0)
    frame.addFromList(paras, c)
    if paras:
        raise SystemExit(f"Letter to {to[0]} runs past one page. Shorten it.")
    c.showPage()


def main(cfg_path, out):
    cfg = json.load(open(cfg_path))
    if os.path.isdir(out) and any(f.endswith(".pdf") for f in os.listdir(out)):
        raise SystemExit(f"{out} already has PDFs in it. Use a new, empty folder.")
    os.makedirs(out, exist_ok=True)
    house, org, credit, former, subjects = bodies(cfg)
    files = []
    for item in cfg["letters"]:
        to = item["to"]
        if not 2 <= len(to) <= 5:
            raise SystemExit(f"{item['name']}: address must be 2 to 5 lines")
        for line in to:
            if ADDR_X + stringWidth(line, "Helvetica", 11) >= ADDR_MAX_X:
                raise SystemExit(f"{item['name']}: address line too long for the window: {line!r}")
        kind = item.get("kind", "house")
        if kind not in ("house", "org", "credit", "former"):
            raise SystemExit(f"{item['name']}: kind must be house, org, credit or former")
        if kind == "former":
            who = item["former_name"]
            subject, body = f"Re: {who} is not at this address", former(who)
        else:
            subject, body = subjects[kind], {"house": house, "org": org, "credit": credit}[kind]
        if stringWidth(subject, "Helvetica-Bold", 11) > LETTER[0] - 2.0 * inch:
            raise SystemExit(f"{item['name']}: subject line too long for the page. Shorten the name.")
        safe = re.sub(r'[\\/:*?"<>|]+', "-", item["name"]).strip(" .-") or "sender"
        path = os.path.join(out, f"Opt-out letter - {safe}.pdf")
        c = canvas.Canvas(path, pagesize=LETTER)
        draw(c, cfg, to, subject, body)
        c.save()
        assert len(PdfReader(path).pages) == 1
        files.append(path)

    w = PdfWriter()
    for p in files:
        w.append(p)
    extras = 0
    for extra in cfg.get("extra_pages", []):
        # A one-page form, already signed by the person. The letter layout puts
        # the address where the OptOutPrescreen permanent form prints its own,
        # so that form can ride in the batch. Check any other form first.
        w.add_page(PdfReader(extra["path"]).pages[extra.get("page", 1) - 1])
        extras += 1
    merged = os.path.join(out, f"Mail batch - {len(files) + extras} pieces.pdf")
    w.write(merged)
    pieces = len(files) + extras
    print(f"{len(files)} letters + {extras} extra pages = {pieces} pieces")
    print(f"Merged PDF: {merged}")
    print(f"LetterStream estimate: {pieces} x ${PRICE_PER_LETTER:.2f} = ${pieces * PRICE_PER_LETTER:.2f}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
