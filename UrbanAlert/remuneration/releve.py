# ==========================================
# RELEVÉ MENSUEL DU CITOYEN (lot 4) : PDF
# Points gagnés, points devenus disponibles et paiements (simulés) du
# mois, puis le détail de chaque ligne.
# ==========================================

import io

from django.db.models import Q, Sum
from django.utils import timezone
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from xml.sax.saxutils import escape

from points.models import MouvementPoints
from rapports.pdf_generator import GRIS_CLAIR, GRIS_MOYEN, ORANGE, TEXTE_SOMBRE, VERT_FONCE

from .models import DemandePaiement
from .services import SIMULATION, bornes_du_mois, gnf, nom_du_mois, soldes, telephone_masque

ETATS_COURTS = {
    DemandePaiement.EN_ATTENTE: 'En attente',
    DemandePaiement.PAYEE: 'Payée (simulé)',
    DemandePaiement.REFUSEE: 'Refusée',
    DemandePaiement.ANNULEE: 'Annulée',
}


def mois_du_releve(utilisateur, limite=24):
    """Mois pour lesquels un relevé existe : du premier mouvement à aujourd'hui (plus récent d'abord)."""
    premier = MouvementPoints.objects.filter(utilisateur=utilisateur).order_by('date').values_list('date', flat=True).first()
    depart = timezone.localtime(premier or utilisateur.date_creation or timezone.now())
    maintenant = timezone.localtime(timezone.now())
    annee, mois = maintenant.year, maintenant.month
    resultat = []
    while (annee, mois) >= (depart.year, depart.month) and len(resultat) < limite:
        resultat.append({'mois': f"{annee}-{mois:02d}", 'libelle': nom_du_mois(annee, mois)})
        annee, mois = (annee, mois - 1) if mois > 1 else (annee - 1, 12)
    return resultat


def date_courte(d):
    return timezone.localtime(d).strftime('%d/%m/%Y') if d else ''


def generer_releve(utilisateur, annee, mois):
    debut, suivant = bornes_du_mois(annee, mois)
    periode = nom_du_mois(annee, mois)

    mouvements = list(
        MouvementPoints.objects.filter(utilisateur=utilisateur, date__gte=debut, date__lt=suivant).order_by('date', 'id')
    )
    gagnes = sum(m.points for m in mouvements)
    liberes = MouvementPoints.objects.filter(
        utilisateur=utilisateur, disponible_le__gte=debut, disponible_le__lt=suivant,
    ).aggregate(total=Sum('points'))['total'] or 0
    demandes = list(
        DemandePaiement.objects.filter(utilisateur=utilisateur)
        .filter(Q(date_demande__gte=debut, date_demande__lt=suivant) | Q(date_traitement__gte=debut, date_traitement__lt=suivant))
        .select_related('quartier').order_by('date_demande', 'id')
    )
    payees = [d for d in demandes if d.etat == DemandePaiement.PAYEE and debut <= d.date_traitement < suivant]
    solde = soldes(utilisateur)

    styles = getSampleStyleSheet()
    titre = ParagraphStyle('titre', parent=styles['Title'], textColor=VERT_FONCE, alignment=TA_LEFT, fontSize=20, spaceAfter=4)
    sous_titre = ParagraphStyle('sous', parent=styles['Normal'], textColor=TEXTE_SOMBRE, fontSize=10, leading=14)
    section = ParagraphStyle('section', parent=styles['Heading2'], textColor=TEXTE_SOMBRE, fontSize=13, spaceBefore=14, spaceAfter=6)
    cellule = ParagraphStyle('cellule', parent=styles['Normal'], fontSize=8.5, leading=11, textColor=TEXTE_SOMBRE)
    avertissement = ParagraphStyle('avert', parent=styles['Normal'], fontSize=10, leading=14, textColor=colors.white)

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.8 * cm, bottomMargin=1.8 * cm,
        title=f"Relevé UrbanAlert {periode}", author="UrbanAlert",
    )
    largeur = A4[0] - 4 * cm
    elements = [
        Paragraph(f"Relevé de points : {periode}", titre),
        Paragraph(
            f"UrbanAlert, République de Guinée. Compte <b>{escape(utilisateur.username)}</b>"
            + (f", téléphone vérifié {telephone_masque(utilisateur.telephone)}" if utilisateur.telephone_verifie else '')
            + f". Édité le {date_courte(timezone.now())}.",
            sous_titre,
        ),
        Spacer(1, 8),
    ]
    bandeau = Table([[Paragraph(f"<b>{SIMULATION}</b> Les montants et références sont des essais.", avertissement)]],
                    colWidths=[largeur])
    bandeau.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), ORANGE),
        ('LEFTPADDING', (0, 0), (-1, -1), 10), ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
    ]))
    elements += [bandeau, Paragraph("Le mois en bref", section)]

    resume = [
        ['Points gagnés ce mois', f"{gagnes:+d}" if gagnes else '0'],
        ['Points devenus disponibles ce mois', f"{liberes:+d}" if liberes else '0'],
        ['Paiements reçus ce mois', f"{sum(d.points for d in payees)} points, soit {gnf(sum(d.montant for d in payees))}"],
        ["Aujourd'hui : points disponibles", f"{solde['disponibles']} ({gnf(solde['disponibles_gnf'])})"],
        ["Aujourd'hui : points en attente", f"{solde['en_attente']} (réparation pas encore confirmée)"],
    ]
    tableau = Table(resume, colWidths=[largeur * 0.5, largeur * 0.5])
    tableau.setStyle(TableStyle([
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('TEXTCOLOR', (0, 0), (-1, -1), TEXTE_SOMBRE),
        ('FONTNAME', (1, 0), (1, -1), 'Helvetica-Bold'),
        ('LINEBELOW', (0, 0), (-1, -2), 0.5, GRIS_MOYEN),
        ('TOPPADDING', (0, 0), (-1, -1), 5), ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
    ]))
    elements.append(tableau)

    def grille(entetes, lignes, parts):
        t = Table([entetes] + lignes, colWidths=[largeur * p for p in parts], repeatRows=1)
        t.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), VERT_FONCE),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 8.5),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, GRIS_CLAIR]),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('ALIGN', (-2, 1), (-2, -1), 'RIGHT'),
            ('TOPPADDING', (0, 0), (-1, -1), 4), ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ]))
        return t

    elements.append(Paragraph("Mouvements de points", section))
    if mouvements:
        elements.append(grille(
            ['Date', 'Libellé', 'Points', 'État'],
            [[
                date_courte(m.date), Paragraph(escape(m.libelle), cellule), f"{m.points:+d}",
                f"Disponible le {date_courte(m.disponible_le)}" if m.disponible_le else 'En attente',
            ] for m in mouvements],
            [0.13, 0.55, 0.1, 0.22],
        ))
    else:
        elements.append(Paragraph("Aucun point gagné ce mois-ci.", sous_titre))

    elements.append(Paragraph("Demandes de paiement", section))
    if demandes:
        lignes = []
        for d in demandes:
            moyen = f"Cagnotte de {d.quartier.nom}" if d.quartier_id else d.get_moyen_display()
            etat = ETATS_COURTS[d.etat] + (f" : {d.motif_refus}" if d.etat == DemandePaiement.REFUSEE else '')
            lignes.append([
                date_courte(d.date_demande), Paragraph(escape(moyen), cellule), str(d.points), gnf(d.montant),
                Paragraph(escape(etat) + (f"<br/>{d.reference}" if d.reference else ''), cellule),
            ])
        t = grille(['Demandée le', 'Moyen', 'Points', 'Montant', 'État'], lignes, [0.15, 0.27, 0.1, 0.16, 0.32])
        t.setStyle(TableStyle([('ALIGN', (2, 1), (3, -1), 'RIGHT')]))
        elements.append(t)
    else:
        elements.append(Paragraph("Aucune demande de paiement ce mois-ci.", sous_titre))

    elements += [
        Spacer(1, 14),
        Paragraph(
            "Les points liés à un signalement deviennent disponibles quand les habitants ont confirmé "
            "la réparation. Une demande porte sur les points disponibles ; un refus les rend aussitôt.",
            sous_titre,
        ),
    ]
    doc.build(elements)
    return buffer.getvalue()
