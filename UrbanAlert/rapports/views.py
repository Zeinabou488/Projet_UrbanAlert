# ==========================================
# VUES : MODULE RAPPORTS
# Statistiques, graphiques et génération PDF
# ==========================================

from datetime import timedelta

from django.contrib import messages
from django.core.files.base import ContentFile
from django.db.models import Count
from django.db.models.functions import TruncMonth
from django.http import HttpResponse, FileResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import formats, timezone

from localisation.models import Commune
from signalements.models import (
    CategorieProbleme,
    Signalement,
    STATUT_EN_ATTENTE,
    STATUT_EN_COURS,
    STATUT_REJETE,
    STATUT_RESOLU,
    compter_signalements,
    taux_resolution,
)
from utilisateurs.permissions import moderateur_requis
from .models import RapportPDF
from .pdf_generator import generer_pdf_rapport


# Durée couverte par chaque type de rapport
DUREES_RAPPORT = {'hebdomadaire': 7, 'mensuel': 30}


# ==========================================
# VUE : TABLEAU DE STATISTIQUES
# Accessible aux administrateurs
# ==========================================

@moderateur_requis
def statistiques(request):
    """
    Page de statistiques complètes :
    - Signalements par catégorie et commune
    - Taux de résolution
    - Délai moyen
    - Top 10 plus votés
    - Évolution mensuelle
    """

    # --- Signalements par catégorie ---
    par_categorie = (
        CategorieProbleme.objects
        .annotate(nb=compter_signalements('sous_categories__signalements'))
        .order_by('-nb')
    )

    # --- Signalements par commune ---
    par_commune = (
        Commune.objects
        .annotate(nb=compter_signalements('quartiers__signalements'))
        .order_by('-nb')
    )

    # --- Compteurs globaux (une seule requête) ---
    compteurs = Signalement.objects.aggregate(
        total=Count('id'),
        resolus=Count('id', filter=Signalement.filtre_statut(STATUT_RESOLU)),
        rejetes=Count('id', filter=Signalement.filtre_statut(STATUT_REJETE)),
        en_attente=Count('id', filter=Signalement.filtre_statut(STATUT_EN_ATTENTE)),
        en_cours=Count('id', filter=Signalement.filtre_statut(STATUT_EN_COURS)),
    )
    total = compteurs['total']
    resolus = compteurs['resolus']

    # Taux calculé sans les signalements rejetés (doublons, faux signalements)
    taux_global = taux_resolution(resolus, total - compteurs['rejetes'])

    # --- Taux de résolution par commune (une seule requête) ---
    communes = Commune.objects.annotate(
        nb_total=compter_signalements('quartiers__signalements'),
        nb_resolus=compter_signalements(
            'quartiers__signalements', statut__code=STATUT_RESOLU
        ),
        nb_rejetes=compter_signalements(
            'quartiers__signalements', statut__code=STATUT_REJETE
        ),
    )
    taux_par_commune = [
        {
            'commune': commune.nom,
            'total': commune.nb_total,
            'resolus': commune.nb_resolus,
            'taux': taux_resolution(commune.nb_resolus, commune.nb_total - commune.nb_rejetes),
        }
        for commune in communes
    ]

    # --- Top 10 signalements les plus votés ---
    top_votes = (
        Signalement.objects
        .annotate(nb_votes=Count('votes'))
        .order_by('-nb_votes')[:10]
    )

    # --- Évolution mensuelle sur 12 mois ---
    evolution_mensuelle = (
        Signalement.objects
        .annotate(mois=TruncMonth('date_creation'))
        .values('mois')
        .annotate(nb=Count('id'))
        .order_by('mois')
    )

    # Préparer les données pour Chart.js (JSON-friendly)
    # Mois en français (« juin 2026 ») au lieu de strftime, qui donnait « Jun 2026 »
    evolution_mensuelle = [e for e in evolution_mensuelle if e['mois']]
    labels_mois = [formats.date_format(e['mois'], 'F Y') for e in evolution_mensuelle]
    data_mois = [e['nb'] for e in evolution_mensuelle]

    labels_cat = [c.nom for c in par_categorie]
    data_cat = [c.nb for c in par_categorie]

    labels_com = [c.nom for c in par_commune]
    data_com = [c.nb for c in par_commune]

    context = {
        'par_categorie': par_categorie,
        'par_commune': par_commune,
        'taux_resolution': taux_global,
        'taux_par_commune': taux_par_commune,
        'top_votes': top_votes,
        'evolution_mensuelle': evolution_mensuelle,
        'total': total,
        'resolus': resolus,
        'en_attente': compteurs['en_attente'],
        'en_cours': compteurs['en_cours'],
        # JSON pour Chart.js
        'labels_mois': labels_mois,
        'data_mois': data_mois,
        'labels_cat': labels_cat,
        'data_cat': data_cat,
        'labels_com': labels_com,
        'data_com': data_com,
    }

    return render(request, 'rapports/statistiques.html', context)


# ==========================================
# VUE : LISTE DES RAPPORTS GÉNÉRÉS
# ==========================================

@moderateur_requis
def liste_rapports(request):
    """Affiche l'historique des rapports PDF générés."""

    rapports = RapportPDF.objects.select_related('genere_par').order_by('-date_generation')
    return render(request, 'rapports/liste_rapports.html', {'rapports': rapports})


# ==========================================
# VUE : GÉNÉRER UN RAPPORT PDF
# Hebdomadaire ou mensuel, avec ReportLab
# ==========================================

@moderateur_requis
def generer_rapport(request):
    """
    Génère un rapport PDF et l'archive dans la base.
    Type : hebdomadaire (7 derniers jours) ou mensuel (30 jours).
    """

    if request.method == 'POST':
        type_rapport = request.POST.get('type_rapport', 'hebdomadaire')

        if type_rapport not in DUREES_RAPPORT:
            messages.error(request, "Type de rapport inconnu.")
            return redirect('generer_rapport')

        # Calculer la période couverte (date du jour à Conakry)
        aujourd_hui = timezone.localdate()
        debut = aujourd_hui - timedelta(days=DUREES_RAPPORT[type_rapport])
        fin = aujourd_hui

        # Générer le contenu PDF
        pdf_content = generer_pdf_rapport(type_rapport, debut, fin)

        # Sauvegarder le rapport en base
        rapport = RapportPDF(
            type_rapport=type_rapport,
            periode_debut=debut,
            periode_fin=fin,
            genere_par=request.user
        )

        # Sauvegarder le fichier PDF dans prive/rapports/ (non public)
        nom_fichier = f"rapport_{type_rapport}_{debut}_{fin}.pdf"
        rapport.fichier_pdf.save(nom_fichier, ContentFile(pdf_content))
        rapport.save()

        messages.success(request, f"Rapport {type_rapport} généré avec succès.")

        # Proposer le téléchargement immédiat
        return HttpResponse(
            pdf_content,
            content_type='application/pdf',
            headers={
                'Content-Disposition': f'attachment; filename="{nom_fichier}"'
            }
        )

    return render(request, 'rapports/generer_rapport.html')


# ==========================================
# VUE : TÉLÉCHARGER UN RAPPORT ARCHIVÉ
# ==========================================

@moderateur_requis
def telecharger_rapport(request, rapport_id):
    """Télécharge un rapport PDF déjà archivé."""

    rapport = get_object_or_404(RapportPDF, pk=rapport_id)

    if rapport.fichier_pdf:
        return FileResponse(
            rapport.fichier_pdf.open('rb'),
            content_type='application/pdf',
            as_attachment=True,
            filename=f"rapport_{rapport.type_rapport}_{rapport.periode_debut}.pdf"
        )

    messages.error(request, "Fichier PDF introuvable.")
    return redirect('liste_rapports')
