"""
Service de génération PDF — Galilée 2026
Utilise ReportLab
"""
from io import BytesIO
from django.utils import timezone


def generer_recu_pdf(participant):
    """
    Génère un reçu PDF pour un participant.
    Retourne un BytesIO contenant le PDF.
    """
    try:
        from reportlab.lib.pagesizes import A5
        from reportlab.lib.units import mm
        from reportlab.lib.colors import HexColor, white, black
        from reportlab.pdfgen import canvas
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.platypus import Paragraph
    except ImportError:
        return _generer_recu_html_fallback(participant)

    buffer = BytesIO()
    w, h = A5  # 148 x 210 mm

    c = canvas.Canvas(buffer, pagesize=A5)

    # Couleurs
    navy = HexColor('#0d1b2a')
    gold = HexColor('#c9a84c')
    gold_light = HexColor('#e8c96a')
    cream = HexColor('#faf6ed')
    green = HexColor('#16a34a')
    mid = HexColor('#4a5568')
    light = HexColor('#718096')
    dark_navy = HexColor('#162032')

    paiement = participant.paiement_set.first()

    # ── Fond ──────────────────────────────────────────────────
    c.setFillColor(navy)
    c.rect(0, 0, w, h, fill=1, stroke=0)

    # ── Bandeau doré en haut ──────────────────────────────────
    c.setFillColor(gold)
    c.rect(0, h - 50*mm, w, 50*mm, fill=1, stroke=0)

    # Titre dans le bandeau
    c.setFillColor(navy)
    c.setFont('Helvetica-Bold', 22)
    c.drawCentredString(w/2, h - 18*mm, 'GALILÉE 2026')
    c.setFont('Helvetica', 9)
    c.drawCentredString(w/2, h - 26*mm, "Paroisse Saint Joseph Artisan d'Attécoubé")
    c.setFont('Helvetica-Bold', 10)
    c.drawCentredString(w/2, h - 35*mm, 'REÇU DE PAIEMENT')

    # ── Numéro de reçu ────────────────────────────────────────
    c.setFillColor(gold)
    c.setFont('Helvetica-Bold', 11)
    c.drawCentredString(w/2, h - 57*mm, f'N° {participant.numero_recu}')

    # ── Bloc montant ─────────────────────────────────────────
    c.setFillColor(dark_navy)
    c.roundRect(10*mm, h - 95*mm, w - 20*mm, 28*mm, 4*mm, fill=1, stroke=0)
    c.setFillColor(light)
    c.setFont('Helvetica', 8)
    c.drawCentredString(w/2, h - 72*mm, 'MONTANT PAYÉ')
    c.setFillColor(gold)
    c.setFont('Helvetica-Bold', 22)
    c.drawCentredString(w/2, h - 84*mm, '5 000 FCFA')

    # ── Informations participant ──────────────────────────────
    fields = [
        ('NOM COMPLET', participant.nom_complet),
        ('CONTACT', participant.contact),
        ('QUARTIER', participant.quartier),
        ('MODE DE PAIEMENT', paiement.get_mode_display() if paiement else 'N/A'),
        ('DATE', participant.date_inscription.strftime('%d/%m/%Y à %H:%M')),
        ('STATUT', '✓ VALIDÉ'),
    ]

    y = h - 105*mm
    for i, (label, value) in enumerate(fields):
        bg = HexColor('#162032') if i % 2 == 0 else HexColor('#1a2540')
        c.setFillColor(bg)
        c.rect(10*mm, y - 11*mm, w - 20*mm, 12*mm, fill=1, stroke=0)

        c.setFillColor(light)
        c.setFont('Helvetica', 7)
        c.drawString(14*mm, y - 3*mm, label)

        val_color = green if label == 'STATUT' else HexColor('#e8f0fe')
        c.setFillColor(val_color)
        c.setFont('Helvetica-Bold', 9)
        c.drawString(14*mm, y - 9.5*mm, str(value))
        y -= 13*mm

    # ── Séparateur ────────────────────────────────────────────
    c.setStrokeColor(HexColor('#1e3050'))
    c.setLineWidth(0.5)
    c.line(10*mm, y - 3*mm, w - 10*mm, y - 3*mm)

    # ── Message de bas de page ────────────────────────────────
    c.setFillColor(light)
    c.setFont('Helvetica-Oblique', 7)
    c.drawCentredString(w/2, y - 10*mm, 'Conservez ce reçu comme preuve de votre inscription.')
    c.drawCentredString(w/2, y - 15*mm, 'Il vous sera demandé le jour de l\'événement.')

    c.setFillColor(HexColor('#3a5070'))
    c.setFont('Helvetica', 6)
    c.drawCentredString(w/2, 8*mm, "Paroisse Saint Joseph Artisan d'Attécoubé — Attécoubé, Abidjan — Côte d'Ivoire")

    c.save()
    buffer.seek(0)
    return buffer


def generer_liste_pdf(queryset):
    """
    Génère un fichier PDF de la liste des participants.
    """
    try:
        from reportlab.lib.pagesizes import A4, landscape
        from reportlab.lib.units import mm
        from reportlab.lib.colors import HexColor, white
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib import colors
    except ImportError:
        return BytesIO(b"ReportLab non disponible.")

    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=landscape(A4),
        topMargin=15*mm, bottomMargin=15*mm,
        leftMargin=15*mm, rightMargin=15*mm
    )

    navy = HexColor('#0d1b2a')
    gold = HexColor('#c9a84c')
    green = HexColor('#16a34a')
    cream = HexColor('#f5f0e8')
    light_bg = HexColor('#f8fafc')

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'title', fontName='Helvetica-Bold', fontSize=16,
        textColor=navy, spaceAfter=4
    )
    sub_style = ParagraphStyle(
        'sub', fontName='Helvetica', fontSize=9,
        textColor=HexColor('#4a5568'), spaceAfter=12
    )
    cell_style = ParagraphStyle(
        'cell', fontName='Helvetica', fontSize=8, textColor=navy
    )

    total = queryset.count()
    payes = queryset.filter(paiement_set__statut='valide').distinct().count()
    date_str = timezone.now().strftime('%d/%m/%Y à %H:%M')

    elements = [
        Paragraph("GALILÉE 2026 — Liste des participants", title_style),
        Paragraph(
            f"Paroisse Saint Joseph Artisan d'Attécoubé | "
            f"Total : {total} inscrits | Payés : {payes} | Export : {date_str}",
            sub_style
        ),
        Spacer(1, 5*mm),
    ]

    # En-têtes
    headers = ['#', 'Nom', 'Prénom', 'Contact', 'Quartier', 'Allergies', 'Mode Paiement', 'Statut', 'Date']

    data = [headers]
    for i, p in enumerate(queryset, 1):
        paiement = p.paiement_set.first()
        data.append([
            str(i),
            p.nom,
            p.prenom,
            p.contact,
            p.quartier,
            p.allergies or '—',
            paiement.get_mode_display() if paiement else '—',
            paiement.get_statut_display() if paiement else 'En attente',
            p.date_inscription.strftime('%d/%m/%Y %H:%M'),
        ])

    col_widths = [10*mm, 25*mm, 25*mm, 28*mm, 30*mm, 35*mm, 30*mm, 22*mm, 35*mm]

    table = Table(data, colWidths=col_widths, repeatRows=1)
    table.setStyle(TableStyle([
        # En-tête
        ('BACKGROUND', (0, 0), (-1, 0), navy),
        ('TEXTCOLOR', (0, 0), (-1, 0), gold),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 8),
        ('TOPPADDING', (0, 0), (-1, 0), 5),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 5),
        # Corps
        ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 1), (-1, -1), 7.5),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [white, light_bg]),
        ('GRID', (0, 0), (-1, -1), 0.3, HexColor('#d1cfc8')),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 1), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 1), (-1, -1), 4),
        ('LEFTPADDING', (0, 0), (-1, -1), 4),
    ]))
    elements.append(table)

    doc.build(elements)
    buffer.seek(0)
    return buffer


def generer_liste_excel(queryset):
    """
    Génère un fichier Excel de la liste des participants.
    """
    try:
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
        from openpyxl.utils import get_column_letter
    except ImportError:
        return BytesIO(b"openpyxl non disponible.")

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Participants Galilée 2026"

    # Styles
    navy_fill = PatternFill(start_color="0D1B2A", end_color="0D1B2A", fill_type="solid")
    gold_fill = PatternFill(start_color="C9A84C", end_color="C9A84C", fill_type="solid")
    green_fill = PatternFill(start_color="DCFCE7", end_color="DCFCE7", fill_type="solid")
    yellow_fill = PatternFill(start_color="FEF9C3", end_color="FEF9C3", fill_type="solid")
    alt_fill = PatternFill(start_color="F8F6F0", end_color="F8F6F0", fill_type="solid")

    header_font = Font(name='Calibri', bold=True, color="C9A84C", size=11)
    title_font = Font(name='Calibri', bold=True, color="FFFFFF", size=13)
    body_font = Font(name='Calibri', size=10)
    bold_font = Font(name='Calibri', bold=True, size=10)

    thin_border = Border(
        left=Side(style='thin', color='E2D9C8'),
        right=Side(style='thin', color='E2D9C8'),
        top=Side(style='thin', color='E2D9C8'),
        bottom=Side(style='thin', color='E2D9C8')
    )

    center = Alignment(horizontal='center', vertical='center')
    left = Alignment(horizontal='left', vertical='center')

    # ── Titre ────────────────────────────────────────────────
    ws.merge_cells('A1:I1')
    title_cell = ws['A1']
    title_cell.value = "GALILÉE 2026 — Liste des participants"
    title_cell.font = title_font
    title_cell.fill = navy_fill
    title_cell.alignment = center
    ws.row_dimensions[1].height = 30

    ws.merge_cells('A2:I2')
    sub_cell = ws['A2']
    payes = queryset.filter(paiement_set__statut='valide').distinct().count()
    sub_cell.value = (
        f"Paroisse Saint Joseph Artisan d'Attécoubé | "
        f"Total : {queryset.count()} inscrits | Payés : {payes} | "
        f"Export : {timezone.now().strftime('%d/%m/%Y à %H:%M')}"
    )
    sub_cell.font = Font(name='Calibri', italic=True, size=9, color="4A5568")
    sub_cell.fill = PatternFill(start_color="F5F0E8", end_color="F5F0E8", fill_type="solid")
    sub_cell.alignment = center
    ws.row_dimensions[2].height = 18

    # ── En-têtes ─────────────────────────────────────────────
    headers = ['#', 'Nom', 'Prénom', 'Contact', 'Quartier', 'Allergies', 'Mode Paiement', 'Statut', 'Date inscription']
    col_widths = [5, 18, 18, 18, 22, 28, 18, 14, 22]

    for col_num, (header, width) in enumerate(zip(headers, col_widths), 1):
        cell = ws.cell(row=3, column=col_num, value=header)
        cell.font = header_font
        cell.fill = navy_fill
        cell.alignment = center
        cell.border = thin_border
        ws.column_dimensions[get_column_letter(col_num)].width = width

    ws.row_dimensions[3].height = 22
    ws.freeze_panes = 'A4'

    # ── Données ───────────────────────────────────────────────
    for row_num, p in enumerate(queryset, 1):
        paiement = p.paiement_set.first()
        statut = paiement.get_statut_display() if paiement else 'En attente'
        mode = paiement.get_mode_display() if paiement else '—'
        est_paye = paiement and paiement.statut == 'valide'

        row_data = [
            row_num,
            p.nom,
            p.prenom,
            p.contact,
            p.quartier,
            p.allergies or '—',
            mode,
            statut,
            p.date_inscription.strftime('%d/%m/%Y %H:%M'),
        ]
        row_idx = row_num + 3
        for col_num, value in enumerate(row_data, 1):
            cell = ws.cell(row=row_idx, column=col_num, value=value)
            cell.font = body_font
            cell.border = thin_border
            cell.alignment = center if col_num in (1, 7, 8, 9) else left

            # Alternance de couleurs
            if row_num % 2 == 0:
                cell.fill = alt_fill

        # Colorer le statut
        statut_cell = ws.cell(row=row_idx, column=8)
        statut_cell.fill = green_fill if est_paye else yellow_fill
        statut_cell.font = Font(name='Calibri', bold=True, size=10,
                                color="16A34A" if est_paye else "CA8A04")

        ws.row_dimensions[row_idx].height = 18

    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer
