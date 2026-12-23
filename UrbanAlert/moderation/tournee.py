# ==========================================
# FEUILLE DE TOURNÉE (lot 6 bis)
# L'équipe choisit des dossiers dans la file ; le site les range dans un
# ordre de passage court (distances à vol d'oiseau : pas d'itinéraire), et
# produit une page avec la carte et un PDF à imprimer. Chaque arrêt du PDF
# a un code QR qui ouvre la fiche du dossier sur le téléphone, d'où
# l'agent peut dire « Je suis sur place ».
# ==========================================

import io
from xml.sax.saxutils import escape

from django.utils import timezone
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from rapports.pdf_generator import GRIS_CLAIR, GRIS_MOYEN, TEXTE_SOMBRE, VERT_FONCE
from signalements.services import distance_m

ARRETS_MAX = 40
TAILLE_QR = 2.7 * cm


def position(s):
    if s.latitude is None or s.longitude is None:
        return None
    return float(s.latitude), float(s.longitude)


def longueur(chemin, d):
    return sum(d[a][b] for a, b in zip(chemin, chemin[1:]))


def ordonner(signalements):
    """
    Ordre de passage : le plus proche voisin depuis chaque point de départ,
    puis on garde le plus court et on le raccourcit (échanges « 2-opt »).
    Les dossiers sans position GPS passent à la fin. Retourne
    [(signalement, distance depuis l'arrêt précédent en mètres ou None)].
    """
    avec = [s for s in signalements if position(s)]
    sans = [s for s in signalements if not position(s)]
    n = len(avec)
    if n <= 2:
        chemin = list(range(n))
    else:
        pos = [position(s) for s in avec]
        d = [[distance_m(*pos[i], *pos[j]) for j in range(n)] for i in range(n)]
        meilleur = None
        for depart in range(n):
            chemin, restants = [depart], set(range(n)) - {depart}
            while restants:
                suivant = min(restants, key=lambda j: d[chemin[-1]][j])
                chemin.append(suivant)
                restants.remove(suivant)
            if meilleur is None or longueur(chemin, d) < longueur(meilleur, d):
                meilleur = chemin
        chemin = meilleur
        ameliore = True
        while ameliore:
            ameliore = False
            for i in range(1, n - 1):
                for j in range(i + 1, n):
                    nouveau = chemin[:i] + chemin[i:j + 1][::-1] + chemin[j + 1:]
                    if longueur(nouveau, d) + 0.5 < longueur(chemin, d):
                        chemin, ameliore = nouveau, True
    arrets = []
    for rang, i in enumerate(chemin):
        s = avec[i]
        distance = distance_m(*position(avec[chemin[rang - 1]]), *position(s)) if rang else None
        arrets.append((s, distance))
    return arrets + [(s, None) for s in sans]


def distance_lisible(metres):
    if metres is None:
        return ''
    if metres < 1000:
        return f"{round(metres / 10) * 10:.0f} m"
    return f"{metres / 1000:.1f} km".replace('.', ',')


def texte(valeur):
    return escape(str(valeur)).replace('\n', ' ')


def code_qr(lien):
    widget = QrCodeWidget(lien, barLevel='M')
    x1, y1, x2, y2 = widget.getBounds()
    dessin = Drawing(TAILLE_QR, TAILLE_QR, transform=[TAILLE_QR / (x2 - x1), 0, 0, TAILLE_QR / (y2 - y1), 0, 0])
    dessin.add(widget)
    return dessin


def generer_feuille(arrets, titre_service, etablie_par, lien_fiche):
    """
    `arrets` : résultat de ordonner() ; `lien_fiche(signalement)` : adresse
    complète de la fiche du dossier, encodée dans le code QR.
    """
    styles = getSampleStyleSheet()
    titre = ParagraphStyle('titre', parent=styles['Title'], textColor=VERT_FONCE, alignment=TA_LEFT, fontSize=18, spaceAfter=2)
    sous_titre = ParagraphStyle('sous', parent=styles['Normal'], textColor=TEXTE_SOMBRE, fontSize=9.5, leading=13)
    corps = ParagraphStyle('corps', parent=styles['Normal'], fontSize=9, leading=12, textColor=TEXTE_SOMBRE)
    fort = ParagraphStyle('fort', parent=corps, fontName='Helvetica-Bold', fontSize=10.5, leading=13)
    discret = ParagraphStyle('discret', parent=corps, textColor=GRIS_MOYEN, fontSize=8.5, leading=11)
    numero = ParagraphStyle('numero', parent=corps, fontName='Helvetica-Bold', fontSize=16, leading=18,
                            alignment=TA_CENTER, textColor=colors.white)

    total = sum(d for _, d in arrets if d)
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4, leftMargin=1.6 * cm, rightMargin=1.6 * cm, topMargin=1.5 * cm, bottomMargin=1.5 * cm,
        title="Feuille de tournée", author="UrbanAlert",
    )
    elements = [
        Paragraph("Feuille de tournée", titre),
        Paragraph(
            f"{texte(titre_service)} · établie le "
            f"{timezone.localtime().strftime('%d/%m/%Y à %H h %M')} par {texte(etablie_par)} · "
            f"{len(arrets)} arrêt{'s' if len(arrets) > 1 else ''}"
            + (f" · environ {distance_lisible(total)} à vol d'oiseau" if total else ''),
            sous_titre,
        ),
        Paragraph(
            "Ordre de passage calculé au plus court entre les arrêts. Le code QR de chaque arrêt ouvre "
            "la fiche du dossier : sur place, touchez « Je suis sur place ». Document interne au service.",
            discret,
        ),
        Spacer(1, 0.35 * cm),
    ]
    largeur = A4[0] - 3.2 * cm
    for rang, (s, distance) in enumerate(arrets, start=1):
        details = [
            Paragraph(f"N° {s.pk} · {texte(s.titre)}", fort),
            Paragraph(texte(f"{s.sous_categorie.nom} · {s.quartier.nom}, {s.quartier.commune.nom}"), corps),
        ]
        if s.adresse_manuelle:
            details.append(Paragraph(texte(s.adresse_manuelle), corps))
        reperes = [f"Priorité {s.get_priorite_display().lower()}"]
        if s.urgence_active:
            reperes.append("<b>urgence</b>")
        if s.date_echeance and not s.est_clos:
            reperes.append(
                ("<b>en retard</b> depuis le " if s.en_retard else "à traiter avant le ")
                + timezone.localtime(s.date_echeance).strftime('%d/%m')
            )
        reperes.append(texte(s.statut.nom_statut))
        if s.pris_en_charge_par_id:
            nom = s.pris_en_charge_par.get_full_name().strip() or s.pris_en_charge_par.username
            reperes.append(f"pris en charge par {texte(nom)}")
        details.append(Paragraph(" · ".join(reperes), corps))
        description = s.description if len(s.description) <= 260 else s.description[:257] + '…'
        details.append(Paragraph(texte(description), discret))
        pos = position(s)
        details.append(Paragraph(
            (f"Position {pos[0]:.5f}, {pos[1]:.5f}" if pos else "Pas de position GPS")
            + (f" · à {distance_lisible(distance)} de l'arrêt précédent" if distance else ''),
            discret,
        ))
        details.append(Paragraph("[&nbsp;&nbsp;&nbsp;] Fait &nbsp;&nbsp; [&nbsp;&nbsp;&nbsp;] Pas fait &nbsp;&nbsp; Remarque : ______________________________", corps))
        pastille = Table([[Paragraph(str(rang), numero)]], colWidths=[1.1 * cm], rowHeights=[1.1 * cm])
        pastille.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), VERT_FONCE),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('ROUNDEDCORNERS', [6, 6, 6, 6]),
        ]))
        ligne = Table(
            [[pastille, details, code_qr(lien_fiche(s))]],
            colWidths=[1.5 * cm, largeur - 1.5 * cm - TAILLE_QR - 0.4 * cm, TAILLE_QR + 0.4 * cm],
        )
        ligne.setStyle(TableStyle([
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('LINEBELOW', (0, 0), (-1, -1), 0.5, GRIS_CLAIR),
            ('TOPPADDING', (0, 0), (-1, -1), 6), ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ('LEFTPADDING', (0, 0), (0, 0), 0),
        ]))
        elements.append(KeepTogether([ligne]))
    doc.build(elements)
    return buffer.getvalue()
