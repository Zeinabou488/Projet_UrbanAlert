# ==========================================
# ATTESTATION D'ENGAGEMENT CITOYEN (lot 5) : PDF
# Délivrée aux signaleurs certifiés : ce qu'ils ont apporté à la ville
# (problèmes résolus, fiabilité, missions) et les engagements de la charte.
# ==========================================

import io
from xml.sax.saxutils import escape

from django.db.models import Count
from django.utils import timezone
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from points.services import niveau_de
from rapports.pdf_generator import GRIS_MOYEN, TEXTE_SOMBRE, VERT_FONCE
from signalements.models import STATUT_RESOLU, Signalement

from .models import ContributionMission, Participation
from .services import CHARTE, fiabilite_actuelle


def date_longue(d):
    mois = ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre',
            'octobre', 'novembre', 'décembre']
    d = timezone.localtime(d)
    return f"{d.day}{'er' if d.day == 1 else ''} {mois[d.month - 1]} {d.year}"


def nom_affiche(utilisateur):
    complet = f"{utilisateur.first_name} {utilisateur.last_name}".strip()
    return f"{complet} ({utilisateur.username})" if complet else utilisateur.username


def chiffres(utilisateur):
    resolus = Signalement.objects.filter(utilisateur=utilisateur, statut__code=STATUT_RESOLU)
    contributions = ContributionMission.objects.filter(signalement__utilisateur=utilisateur)
    return {
        'envoyes': Signalement.objects.filter(utilisateur=utilisateur).count(),
        'resolus': resolus.count(),
        'communes': resolus.values('quartier__commune').distinct().count(),
        'missions': Participation.objects.filter(utilisateur=utilisateur).count(),
        'valides': contributions.filter(etat=ContributionMission.VALIDEE).count(),
        'services': resolus.values('sous_categorie__categorie').order_by()
        .annotate(n=Count('id')).count(),
    }


def generer_attestation(utilisateur, certification):
    n = niveau_de(utilisateur)
    c = chiffres(utilisateur)
    styles = getSampleStyleSheet()
    titre = ParagraphStyle('titre', parent=styles['Title'], textColor=VERT_FONCE, alignment=TA_LEFT, fontSize=22, spaceAfter=2)
    sous_titre = ParagraphStyle('sous', parent=styles['Normal'], textColor=TEXTE_SOMBRE, fontSize=10, leading=14)
    corps = ParagraphStyle('corps', parent=styles['Normal'], textColor=TEXTE_SOMBRE, fontSize=11.5, leading=17)
    section = ParagraphStyle('section', parent=styles['Heading2'], textColor=TEXTE_SOMBRE, fontSize=13, spaceBefore=14, spaceAfter=6)
    puce = ParagraphStyle('puce', parent=corps, fontSize=10, leading=14, leftIndent=12, bulletIndent=0)

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4, leftMargin=2.2 * cm, rightMargin=2.2 * cm, topMargin=2 * cm, bottomMargin=2 * cm,
        title="Attestation d'engagement citoyen UrbanAlert", author="UrbanAlert",
    )
    largeur = A4[0] - 4.4 * cm
    elements = [
        Paragraph("Attestation d'engagement citoyen", titre),
        Paragraph(f"UrbanAlert, Conakry. Attestation n° <b>{escape(certification.numero)}</b>", sous_titre),
        Spacer(1, 18),
        Paragraph(
            f"UrbanAlert atteste que <b>{escape(nom_affiche(utilisateur))}</b> est <b>signaleur certifié</b> "
            f"depuis le {date_longue(certification.certifie_le)}. Ses signalements aident les services de la "
            "ville de Conakry à repérer et à réparer les problèmes du quotidien.",
            corps,
        ),
        Paragraph("Son engagement en chiffres", section),
    ]
    lignes = [
        ['Niveau', n['nom']],
        ['Problèmes résolus grâce à ses signalements', str(c['resolus'])],
        ['Fiabilité (signalements fondés)', f"{fiabilite_actuelle(utilisateur)} %"],
        ['Signalements envoyés', str(c['envoyes'])],
        ['Communes de Conakry couvertes', str(c['communes'])],
        ['Services aidés', str(c['services'])],
        ['Missions suivies', str(c['missions'])],
        ['Signalements validés pour une mission', str(c['valides'])],
    ]
    tableau = Table(lignes, colWidths=[largeur * 0.65, largeur * 0.35])
    tableau.setStyle(TableStyle([
        ('FONTSIZE', (0, 0), (-1, -1), 10.5),
        ('TEXTCOLOR', (0, 0), (-1, -1), TEXTE_SOMBRE),
        ('FONTNAME', (1, 0), (1, -1), 'Helvetica-Bold'),
        ('LINEBELOW', (0, 0), (-1, -2), 0.5, GRIS_MOYEN),
        ('TOPPADDING', (0, 0), (-1, -1), 6), ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
    ]))
    elements += [tableau, Paragraph("Les engagements de la charte qu'il a acceptée", section)]
    elements += [Paragraph(escape(texte), puce, bulletText='•') for texte in CHARTE]
    cadre = Table([[Paragraph(
        f"Délivrée le {date_longue(timezone.now())}. Cette attestation reste valable tant que le titre de "
        f"signaleur certifié n'est pas retiré et que la fiabilité reste d'au moins 95 %.",
        ParagraphStyle('pied', parent=sous_titre, textColor=colors.white),
    )]], colWidths=[largeur])
    cadre.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), VERT_FONCE),
        ('LEFTPADDING', (0, 0), (-1, -1), 10), ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
    ]))
    elements += [Spacer(1, 22), cadre]
    doc.build(elements)
    return buffer.getvalue()
