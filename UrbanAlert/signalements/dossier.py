# ==========================================
# DOSSIER PDF D'UN SIGNALEMENT (lot 4 bis)
# Ce que le service transmet à l'AGEROUTE ou à la police : le problème,
# sa position, ses photos, la cause déclarée (véhicule, plaque), le suivi
# « casseur-payeur », les réponses du service et l'historique.
# Réservé au service concerné et à l'administration.
# ==========================================

import io
from xml.sax.saxutils import escape

from django.utils import timezone
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from rapports.pdf_generator import GRIS_CLAIR, GRIS_MOYEN, TEXTE_SOMBRE, VERT_FONCE

from .models import CauseDegat, PhotoSignalement, ReponseService, VideoSignalement

PHOTOS_MAX_DOSSIER = 4
LARGEUR_PHOTO = 7.6 * cm


def date_longue(d):
    return timezone.localtime(d).strftime('%d/%m/%Y à %H h %M') if d else '—'


def gnf(montant):
    return f"{montant:,}".replace(',', ' ') + ' GNF'


def texte(valeur):
    return escape(str(valeur)).replace('\n', '<br/>')


def image(photo):
    """Photo réduite à la largeur d'une colonne (None si le fichier manque)."""
    try:
        img = Image(photo.fichier.path)
    except Exception:
        return None
    rapport = img.imageHeight / img.imageWidth if img.imageWidth else 0.75
    img.drawWidth = LARGEUR_PHOTO
    img.drawHeight = min(LARGEUR_PHOTO * rapport, 9 * cm)
    return img


def generer_dossier(signalement, montrer_contact, identite):
    """
    `montrer_contact` : coordonnées de l'auteur (jamais celles d'un auteur
    anonyme pour un agent) ; `identite` : l'administrateur général voit le
    nom de l'auteur d'un signalement anonyme.
    """
    s = signalement
    categorie = s.sous_categorie.categorie
    cause = CauseDegat.objects.filter(signalement=s).first()
    video = VideoSignalement.objects.filter(signalement=s).first()
    reponses = list(ReponseService.objects.filter(signalement=s, masquee=False).order_by('date'))
    historique = list(s.historiques.select_related('nouveau_statut', 'admin').order_by('date_changement'))
    photos = {
        moment: list(s.photos.filter(moment=moment))[:PHOTOS_MAX_DOSSIER]
        for moment in (PhotoSignalement.MOMENT_AVANT, PhotoSignalement.MOMENT_APRES)
    }

    styles = getSampleStyleSheet()
    titre = ParagraphStyle('titre', parent=styles['Title'], textColor=VERT_FONCE, alignment=TA_LEFT, fontSize=18, spaceAfter=4)
    sous_titre = ParagraphStyle('sous', parent=styles['Normal'], textColor=TEXTE_SOMBRE, fontSize=10, leading=14)
    section = ParagraphStyle('section', parent=styles['Heading2'], textColor=TEXTE_SOMBRE, fontSize=12.5, spaceBefore=12, spaceAfter=5)
    corps = ParagraphStyle('corps', parent=styles['Normal'], fontSize=9.5, leading=13, textColor=TEXTE_SOMBRE)
    cellule = ParagraphStyle('cellule', parent=corps, fontSize=9, leading=12)
    etiquette = ParagraphStyle('etiquette', parent=cellule, textColor=GRIS_MOYEN)

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.8 * cm, bottomMargin=1.8 * cm,
        title=f"Dossier du signalement n° {s.pk}", author="UrbanAlert",
    )

    def tableau(lignes):
        t = Table(
            [[Paragraph(texte(a), etiquette), Paragraph(b, cellule)] for a, b in lignes],
            colWidths=[4.6 * cm, 12.4 * cm],
        )
        t.setStyle(TableStyle([
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('LINEBELOW', (0, 0), (-1, -1), 0.4, GRIS_CLAIR),
            ('TOPPADDING', (0, 0), (-1, -1), 3), ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ]))
        return t

    elements = [
        Paragraph(f"Dossier du signalement n° {s.pk}", titre),
        Paragraph(
            f"{texte(categorie.service or categorie.nom)} · établi le {date_longue(timezone.now())} "
            "par UrbanAlert. Document à usage du service : il contient des informations privées "
            "(plaque, coordonnées) à ne pas publier.",
            sous_titre,
        ),
        Paragraph("Le problème", section),
        tableau([
            ("Titre", texte(s.titre)),
            ("Type", texte(f"{categorie.nom} › {s.sous_categorie.nom}")),
            ("Statut", texte(s.statut.nom_statut) + (" (urgence)" if s.urgence_active else '')),
            ("Priorité", texte(s.get_priorite_display())),
            ("Signalé le", date_longue(s.date_creation)),
            ("À traiter avant le", date_longue(s.date_echeance)),
            ("Résolu le", date_longue(s.date_resolution)),
            ("Lieu", texte(f"{s.quartier.nom}, {s.quartier.commune.nom}") + (
                f"<br/>{texte(s.adresse_manuelle)}" if s.adresse_manuelle else ''
            )),
            ("Position GPS", f"{s.latitude}, {s.longitude}" if s.latitude is not None else "Non indiquée"),
            ("Description", texte(s.description)),
        ]),
    ]

    auteur = s.utilisateur
    if auteur is None:
        lignes_auteur = [("Auteur", "Visiteur sans compte")]
    elif s.est_anonyme and not identite:
        lignes_auteur = [("Auteur", "Anonyme (identité réservée à l'administration)")]
    else:
        lignes_auteur = [("Auteur", texte(auteur.username) + (" (anonyme sur le site)" if s.est_anonyme else ''))]
        if montrer_contact:
            lignes_auteur += [("Email", texte(auteur.email or '—')), ("Téléphone", texte(auteur.telephone or '—'))]
    elements += [Paragraph("Auteur", section), tableau(lignes_auteur)]

    if cause:
        lignes = [
            ("Véhicule", texte(cause.get_vehicule_display())),
            ("Plaque", texte(cause.plaque or "Non relevée")),
            ("Date des faits", date_longue(cause.date_faits)),
            ("Ce que l'auteur a vu", texte(cause.recit or '—')),
            ("Responsable identifié", "Oui, le " + date_longue(cause.date_identification) if cause.responsable_identifie else "Non"),
            ("Véhicule immobilisé", "Oui" if cause.vehicule_immobilise else "Non"),
            ("Procès-verbal", texte(cause.proces_verbal or '—')),
            ("Préjudice estimé", gnf(cause.montant_prejudice) if cause.montant_prejudice is not None else '—'),
            ("Réparation payée par le responsable", "Oui" if cause.reparation_payee else "Non"),
        ]
        if cause.note_suivi:
            lignes.append(("Note du service", texte(cause.note_suivi)))
        elements += [
            Paragraph("Cause du dégât et suivi « casseur-payeur »", section),
            Paragraph(
                "La plaque est une indication de l'auteur, pas une accusation : elle doit être vérifiée.",
                corps,
            ),
            Spacer(1, 4),
            tableau(lignes),
        ]

    if video:
        elements += [
            Paragraph("Vidéo", section),
            Paragraph(
                f"Une vidéo de {round(video.duree)} secondes accompagne ce signalement "
                f"({'visible de tous' if video.publique else 'visible du service seulement'}). "
                "Elle se consulte sur la fiche de gestion du signalement.",
                corps,
            ),
        ]

    for moment, intitule in ((PhotoSignalement.MOMENT_AVANT, "Photos de l'auteur"),
                             (PhotoSignalement.MOMENT_APRES, "Photos après travaux")):
        images = [img for img in (image(p) for p in photos[moment]) if img]
        if images:
            lignes = [images[i:i + 2] for i in range(0, len(images), 2)]
            if len(lignes[-1]) == 1:
                lignes[-1].append('')
            t = Table(lignes, colWidths=[8.5 * cm, 8.5 * cm])
            t.setStyle(TableStyle([('VALIGN', (0, 0), (-1, -1), 'TOP'), ('BOTTOMPADDING', (0, 0), (-1, -1), 6)]))
            elements += [Paragraph(intitule, section), t]

    if reponses:
        elements.append(Paragraph("Réponses du service", section))
        elements.append(tableau([(date_longue(r.date), texte(r.texte)) for r in reponses]))

    elements.append(Paragraph("Historique", section))
    elements.append(tableau([
        (
            date_longue(h.date_changement),
            texte(h.nouveau_statut.nom_statut) + (f" — {texte(h.commentaire_admin)}" if h.commentaire_admin else ''),
        )
        for h in historique
    ] or [("—", "Aucun changement")]))

    doc.build(elements)
    return buffer.getvalue()
