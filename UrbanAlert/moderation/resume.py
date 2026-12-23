# ==========================================
# RÉSUMÉ DU JOUR D'UN SERVICE (lot 8)
# Ce qui s'est passé dans un service sur une journée (heure de Conakry) :
# nouveaux signalements, qui a pris quoi en charge, résolus par agent,
# rejets, « non » des habitants, commentaires, confirmations ; puis l'état
# du service maintenant (ouverts, en retard, sans personne, urgences).
# Envoyé chaque matin à l'administrateur du service (commande
# resume_quotidien) et montré en haut de la page Journal.
# ==========================================

from datetime import datetime, time, timedelta

from django.db.models import Count
from django.utils import timezone

from interactions.models import Commentaire, Verification, Vote
from signalements.models import STATUT_EN_COURS, STATUT_RESOLU, HistoriqueStatut, Signalement

from .models import ActionModeration
from .services import nom_affiche


def bornes(jour):
    debut = timezone.make_aware(datetime.combine(jour, time.min))
    return debut, debut + timedelta(days=1)


def par_personne(lignes, cle):
    """[(nom, n)] du plus grand au plus petit."""
    from utilisateurs.models import Utilisateur

    comptes = {l[cle]: l['n'] for l in lignes if l[cle]}
    personnes = {u.pk: u for u in Utilisateur.objects.filter(pk__in=comptes)}
    return sorted(
        ({'nom': nom_affiche(personnes[pk]), 'n': n} for pk, n in comptes.items() if pk in personnes),
        key=lambda x: (-x['n'], x['nom']),
    )


def resume(jour, categorie_id=None):
    """Chiffres du jour pour un service (ou toute la plateforme si categorie_id est None)."""
    debut, fin = bornes(jour)
    signalements = Signalement.objects.all()
    sur = {}
    if categorie_id is not None:
        signalements = signalements.filter(sous_categorie__categorie_id=categorie_id)
        sur = {'signalement__sous_categorie__categorie_id': categorie_id}

    prises = (
        signalements.filter(pris_en_charge_le__gte=debut, pris_en_charge_le__lt=fin)
        .values('pris_en_charge_par').annotate(n=Count('id')).order_by()
    )
    historiques = HistoriqueStatut.objects.filter(date_changement__gte=debut, date_changement__lt=fin, **sur)
    resolus = historiques.filter(nouveau_statut__code=STATUT_RESOLU).values('admin').annotate(n=Count('id')).order_by()
    rejets = ActionModeration.objects.filter(
        type_action__in=('rejet', 'invalidation'), date_action__gte=debut, date_action__lt=fin,
    )
    if categorie_id is not None:
        rejets = rejets.filter(categorie_id=categorie_id)
    maintenant = timezone.now()
    ouverts = signalements.ouverts()
    chiffres = {
        'jour': jour.isoformat(),
        'nouveaux': signalements.filter(date_creation__gte=debut, date_creation__lt=fin).count(),
        'urgences_nouvelles': signalements.filter(
            date_creation__gte=debut, date_creation__lt=fin, est_urgence=True,
        ).count(),
        'prises': par_personne(prises, 'pris_en_charge_par'),
        'en_cours': historiques.filter(nouveau_statut__code=STATUT_EN_COURS).count(),
        'resolus': par_personne(resolus, 'admin'),
        'rejetes': rejets.count(),
        'non': Verification.objects.filter(
            date__gte=debut, date__lt=fin, reponse=Verification.NON, **sur,
        ).count(),
        'commentaires': Commentaire.objects.filter(date_commentaire__gte=debut, date_commentaire__lt=fin, **sur).count(),
        'confirmations': Vote.objects.filter(date_vote__gte=debut, date_vote__lt=fin, par_doublon=False, **sur).count(),
        'ouverts': ouverts.count(),
        'en_retard': ouverts.filter(date_echeance__lt=maintenant).count(),
        'sans_personne': ouverts.filter(pris_en_charge_par__isnull=True).count(),
        'urgences': ouverts.filter(est_urgence=True).count(),
    }
    chiffres['nb_prises'] = sum(p['n'] for p in chiffres['prises'])
    chiffres['nb_resolus'] = sum(p['n'] for p in chiffres['resolus'])
    return chiffres


def pluriel(n, singulier, pluriel_=None):
    return f"{n} {singulier if n <= 1 else (pluriel_ or singulier + 's')}"


def detail(personnes):
    return ', '.join(f"{p['nom']} {p['n']}" for p in personnes[:6])


def texte(chiffres):
    """Le résumé en quelques phrases, pour la notification."""
    if chiffres['nouveaux']:
        morceaux = [pluriel(chiffres['nouveaux'], "nouveau signalement", "nouveaux signalements")]
    else:
        morceaux = ["aucun nouveau signalement"]
    if chiffres['urgences_nouvelles']:
        morceaux[-1] += f" (dont {pluriel(chiffres['urgences_nouvelles'], 'urgence')})"
    if chiffres['nb_prises']:
        morceaux.append(f"{pluriel(chiffres['nb_prises'], 'pris en charge', 'pris en charge')} ({detail(chiffres['prises'])})")
    else:
        morceaux.append("aucune prise en charge")
    if chiffres['nb_resolus']:
        morceaux.append(f"{pluriel(chiffres['nb_resolus'], 'résolu')} ({detail(chiffres['resolus'])})")
    if chiffres['rejetes']:
        morceaux.append(pluriel(chiffres['rejetes'], 'rejeté'))
    if chiffres['non']:
        morceaux.append(f"{pluriel(chiffres['non'], '« non »', '« non »')} d'habitants à la vérification")
    if chiffres['commentaires']:
        morceaux.append(pluriel(chiffres['commentaires'], 'commentaire'))
    if chiffres['confirmations']:
        morceaux.append(pluriel(chiffres['confirmations'], 'confirmation'))
    jour = datetime.strptime(chiffres['jour'], '%Y-%m-%d').date()
    veille = jour == timezone.localdate() - timedelta(days=1)
    etat = (
        f"{'Ce matin' if veille else "Aujourd'hui"} : {pluriel(chiffres['ouverts'], 'dossier ouvert', 'dossiers ouverts')}, "
        f"dont {chiffres['en_retard']} en retard et {chiffres['sans_personne']} sans personne"
    )
    if chiffres['urgences']:
        etat += f" ; {pluriel(chiffres['urgences'], 'urgence ouverte', 'urgences ouvertes')}"
    debut = "Hier" if veille else f"Le {jour:%d/%m}"
    return f"{debut} : " + ', '.join(morceaux) + ". " + etat + "."
