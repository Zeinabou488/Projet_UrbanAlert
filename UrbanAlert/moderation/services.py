# ==========================================
# SERVICES : TRAITEMENT DES SIGNALEMENTS
# Règles métier utilisées par l'API. Aucune dépendance à HTTP :
# - ActionRefusee : règle non respectée (message affiché tel quel)
# - ActionInterdite : le compte n'a pas le droit d'agir sur ce
#   signalement (hors de la catégorie de son service, action réservée à
#   l'administrateur du service, dossier pris en charge par un autre agent)
# Chaque action importante est journalisée et prévient les personnes
# concernées (notifications).
# ==========================================

from django.db import transaction
from django.utils import timezone

from interactions import verifications
from interactions.models import Suivi, Vote
from notifications.models import Notification
from notifications.services import agents_du_service, lien_signalement, notifier, suiveurs
from points.services import ajuster as ajuster_points
from signalements.models import (
    STATUT_EN_ATTENTE,
    STATUT_EN_COURS,
    STATUT_REJETE,
    STATUT_RESOLU,
    HistoriqueStatut,
    PhotoSignalement,
    PRIORITES,
    Signalement,
    SousCategorie,
    StatutSignalement,
)
from .models import ActionModeration


# Actions possibles depuis « Modérer » (le rejet et la suppression
# exigent un motif, enregistré dans le journal de modération)
ACTIONS_MODERATION = ('rejet', 'suppression')

PHOTOS_APRES_MAX = 4


class ActionRefusee(Exception):
    """Règle métier non respectée ; le message est affiché tel quel."""


class ActionInterdite(Exception):
    """Ce compte ne peut pas agir sur ce signalement."""


def nom_affiche(utilisateur):
    """Prénom et nom s'ils sont connus (agents), sinon l'identifiant."""
    if utilisateur is None:
        return "un compte supprimé"
    return utilisateur.get_full_name().strip() or utilisateur.username


def verifier_droits(signalement, utilisateur, responsable=True):
    """
    Seul le service de la catégorie (ou l'administrateur général) agit.
    - responsable=True : action réservée à l'administrateur du service
      (rejet, retrait, transfert, doublon, priorité, exemplaire, réponse
      officielle, suivi d'un dégât, commentaires) : question Q18 ;
    - responsable=False : faire avancer le dossier ; aussi permis à un
      agent du service, sauf si un autre agent l'a pris en charge.
    """
    if not utilisateur.du_service(signalement):
        service = signalement.sous_categorie.categorie.service or "le service concerné"
        raise ActionInterdite(
            f"Ce signalement relève de « {service} ». "
            "Vous pouvez le consulter, mais pas le traiter."
        )
    if responsable and not utilisateur.responsable_de(signalement):
        raise ActionInterdite("Cette action est réservée à l'administrateur du service.")
    if not responsable and not utilisateur.peut_traiter(signalement):
        raise ActionInterdite(raison_blocage(signalement, utilisateur))


def raison_blocage(signalement, agent):
    """Pourquoi un agent ne peut pas agir sur ce dossier (lot 6 et 6 bis)."""
    if signalement.pris_en_charge_par_id is not None and signalement.pris_en_charge_par_id != agent.pk:
        return (
            f"Ce dossier est pris en charge par {nom_affiche(signalement.pris_en_charge_par)}. "
            "Demandez à l'administrateur du service de vous le confier."
        )
    if signalement.propose_a_id == agent.pk:
        return "Ce dossier vous est proposé : acceptez-le d'abord."
    if signalement.propose_a_id is not None:
        return f"Ce dossier est proposé à {nom_affiche(signalement.propose_a)}, qui doit encore répondre."
    if signalement.refuse_par_id is not None:
        return "Ce dossier attend une décision de l'administrateur du service."
    return "Vous ne pouvez pas traiter ce dossier."


def prendre_si_libre(signalement, agent):
    """
    Un agent qui agit sur un dossier libre le prend en charge (signalement
    verrouillé, dans la transaction). L'administrateur du service, lui,
    supervise : il agit sans prendre le dossier.
    """
    if agent.responsable_de(signalement):
        return
    if not agent.peut_traiter(signalement):
        raise ActionInterdite(raison_blocage(signalement, agent))
    if signalement.pris_en_charge_par_id is None:
        signalement.pris_en_charge_par = agent
        signalement.pris_en_charge_le = timezone.now()
        signalement.save(update_fields=['pris_en_charge_par', 'pris_en_charge_le', 'date_modification'])
        journaliser(signalement, agent, 'prise_en_charge', f"Pris en charge par {nom_affiche(agent)}")


def verrouiller(signalement):
    """
    Recharge le signalement en le verrouillant jusqu'à la fin de la
    transaction : deux agents qui agissent en même temps ne peuvent pas
    s'écraser l'un l'autre (le second voit le résultat du premier).
    """
    return (
        Signalement.objects.select_for_update(of=('self',))
        .select_related('statut', 'sous_categorie__categorie', 'utilisateur')
        .get(pk=signalement.pk)
    )


def journaliser(signalement, admin, type_action, motif):
    """
    Enregistre une action dans le journal de modération (RG7).
    Le numéro et le titre sont copiés : l'entrée reste lisible même si
    le signalement disparaît un jour de la base.
    """
    return ActionModeration.objects.create(
        signalement=signalement,
        signalement_numero=signalement.pk,
        signalement_titre=signalement.titre[:200],
        categorie_id=signalement.sous_categorie.categorie_id,
        admin=admin,
        type_action=type_action,
        motif=motif or None,
    )


def journaliser_admin(admin, type_action, cible, motif='', categorie=None):
    """
    Lot 8 : action d'administration sans signalement (compte, service,
    barème, réglages, paiement, certification, mission, annonce). `categorie`
    : le service concerné, pour que son administrateur la voie.
    """
    return ActionModeration.objects.create(
        admin=admin, type_action=type_action, cible=str(cible)[:200], motif=motif or None,
        categorie_id=categorie if isinstance(categorie, int) else getattr(categorie, 'pk', None),
    )


def nom_service(signalement):
    return signalement.sous_categorie.categorie.service or "Le service concerné"


# ------------------------------------------
# Statut
# ------------------------------------------

# Statuts qu'un agent de terrain peut donner (lot 6, Q18)
STATUTS_AGENT = (STATUT_EN_COURS, STATUT_RESOLU)

def service_a_des_agents(categorie_id):
    """Le service a au moins un agent actif (lot 7, revue des droits)."""
    from utilisateurs.models import ROLE_AGENT, Utilisateur
    return Utilisateur.objects.filter(service_id=categorie_id, role__nom=ROLE_AGENT, is_active=True).exists()


def clore_reserve_aux_agents(signalement, utilisateur):
    """
    Revue des droits (lot 7) : c'est l'agent qui passe un dossier « en
    cours » puis « résolu » avec la photo de fin de travaux. L'administrateur
    (du service ou général) le confie ; il garde le droit de rouvrir un
    « résolu ». Exception : un service sans agent actif, pour qu'aucun
    dossier ne reste bloqué.
    """
    return (
        not utilisateur.est_agent
        and signalement.statut.code != STATUT_RESOLU
        and service_a_des_agents(signalement.sous_categorie.categorie_id)
    )


MESSAGES_STATUT = {
    STATUT_EN_COURS: "est pris en charge par {service}",
    STATUT_RESOLU: "est résolu",
    STATUT_EN_ATTENTE: "est de nouveau en attente",
}


def changer_statut(signalement, code, note, admin, photos_apres=None):
    """
    Fait avancer un signalement dans le workflow (TRANSITIONS_STATUT).
    - Le rejet passe par moderer() : son motif doit être journalisé.
    - Rouvrir un signalement fermé exige une note.
    - Passer à « résolu » exige une photo « après » (fin de travaux),
      envoyée avec la demande ou déjà ajoutée.
    Retourne le nouveau statut.
    """
    verifier_droits(signalement, admin, responsable=False)
    note = (note or '').strip()
    photos_apres = list(photos_apres or [])

    if code == STATUT_REJETE:
        raise ActionRefusee(
            "Pour rejeter un signalement, utilisez « Modérer » : "
            "le motif sera enregistré dans le journal de modération."
        )
    if len(photos_apres) > PHOTOS_APRES_MAX:
        raise ActionRefusee(f"{PHOTOS_APRES_MAX} photos au maximum.")

    with transaction.atomic():
        signalement = verrouiller(signalement)
        if not signalement.peut_passer_a(code):
            raise ActionRefusee(
                f"Un signalement « {signalement.statut.nom_statut} » ne peut pas "
                f"passer à ce statut."
            )
        if code in STATUTS_AGENT and clore_reserve_aux_agents(signalement, admin):
            raise ActionInterdite(
                "C'est l'agent qui passe le dossier « en cours » puis « résolu », photo à l'appui : "
                "confiez-le à un agent du service."
            )
        if not admin.responsable_de(signalement):
            # Agent de terrain (lot 6, Q18) : en cours et résolu seulement ;
            # il ne rouvre que ce qu'il a lui-même marqué « résolu »
            if code not in STATUTS_AGENT:
                raise ActionInterdite(
                    "Seul l'administrateur du service peut remettre un signalement en attente."
                )
            if signalement.statut.code == STATUT_RESOLU and resolu_par(signalement) != admin.pk:
                raise ActionInterdite(
                    "Seul l'administrateur du service, ou l'agent qui l'a résolu, peut rouvrir ce signalement."
                )
            prendre_si_libre(signalement, admin)
        if signalement.note_obligatoire and not note:
            raise ActionRefusee(
                "Expliquez pourquoi ce signalement est rouvert : "
                "la note de traitement est obligatoire."
            )
        sans_reparation = signalement.sous_categorie.sans_reparation
        if code == STATUT_RESOLU and sans_reparation and not note:
            # Conduite dangereuse (lot 4 bis) : rien à photographier, le service explique
            raise ActionRefusee(
                "Expliquez ce qui a été fait (conducteur identifié, verbalisé, averti…) : "
                "la note est obligatoire pour ce type de signalement."
            )
        if code == STATUT_RESOLU and not sans_reparation and not photos_apres and not signalement.photos.filter(
            moment=PhotoSignalement.MOMENT_APRES
        ).exists():
            raise ActionRefusee(
                "Ajoutez au moins une photo des travaux terminés : elle prouve "
                "au citoyen que le problème est réglé."
            )

        nouveau = StatutSignalement.objects.get(code=code)
        for photo in photos_apres:
            PhotoSignalement.objects.create(
                signalement=signalement, fichier=photo,
                moment=PhotoSignalement.MOMENT_APRES, ajoutee_par=admin,
            )
        HistoriqueStatut.objects.create(
            signalement=signalement,
            ancien_statut=signalement.statut,
            nouveau_statut=nouveau,
            admin=admin,
            commentaire_admin=note or None,
        )
        # Fin du tour de vérification par les habitants (lot 3)
        contestataires = []
        if signalement.statut.code == STATUT_RESOLU and code != STATUT_RESOLU:
            if signalement.conteste:
                # Rouvrir un signalement contesté, c'est confirmer la contestation
                contestataires = verifications.clore_le_tour(signalement, True, admin, note)
                journaliser(signalement, admin, 'contestation', f"Contestation confirmée : {note}")
            else:
                verifications.abandonner_le_tour(signalement)
        signalement.date_confirmation = None
        signalement.conteste = False

        rouvert = signalement.est_clos
        if code == STATUT_RESOLU:
            signalement.oublier_proposition()
        signalement.statut = nouveau
        signalement.date_resolution = timezone.now() if code == STATUT_RESOLU else None
        if rouvert:
            # Un problème qui réapparaît repart avec un nouveau délai
            signalement.fixer_echeance()
        signalement.save()

        phrase = MESSAGES_STATUT.get(code, "a changé de statut").format(service=nom_service(signalement))
        if rouvert and code == STATUT_EN_COURS:
            phrase = "a été rouvert"
        elif code == STATUT_RESOLU and sans_reparation:
            phrase = f"a été traité par {nom_service(signalement)}"
        invites = verifications.invites(signalement) if code == STATUT_RESOLU and not sans_reparation else []
        notifier(
            [p for p in suiveurs(signalement) if p.pk not in invites], Notification.STATUT,
            f"Le signalement « {signalement.titre[:80]} » {phrase}",
            message=note, signalement=signalement, sauf=admin,
        )
        if invites:
            # L'auteur et les premiers qui ont confirmé vérifient la réparation
            fin = timezone.localtime(verifications.fin_verification(signalement))
            notifier(
                [p for p in suiveurs(signalement) if p.pk in invites], Notification.VERIFICATION,
                f"« {signalement.titre[:80]} » est résolu : est-ce vraiment réparé ?",
                message=(
                    f"Le service a joint une photo de fin de travaux. Répondez d'ici le "
                    f"{fin.day} {MOIS[fin.month - 1]} : « oui » avec une photo rapporte "
                    f"3 points ; « non », photo à l'appui, renvoie le problème au service."
                ),
                signalement=signalement, lien=f'/signalements/{signalement.pk}#verification', sauf=admin,
            )
        if contestataires:
            notifier(
                contestataires, Notification.VERIFICATION,
                f"Contestation retenue : « {signalement.titre[:80]} » est rouvert",
                message=f"Merci : le service confirme que le problème n'était pas réglé. {note}",
                signalement=signalement, sauf=admin,
            )
        # Résolu : l'auteur (citoyen) gagne ses points, une seule fois ;
        # contestation confirmée : +10 pour chaque habitant qui l'a contestée
        ajuster_points(signalement)
        if code == STATUT_RESOLU and sans_reparation:
            # Rien à faire vérifier : traitement confirmé tout de suite, points payables
            verifications.confirmer(signalement)
    return nouveau


MOIS = [
    'janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août',
    'septembre', 'octobre', 'novembre', 'décembre',
]


# ------------------------------------------
# Contestation d'une résolution (lot 3)
# ------------------------------------------

DECISIONS_CONTESTATION = ('confirmer', 'refuser')


def resolu_par(signalement):
    """Compte qui a marqué le signalement « résolu » en dernier."""
    etape = (
        HistoriqueStatut.objects.filter(signalement=signalement, nouveau_statut__code=STATUT_RESOLU)
        .order_by('-date_changement', '-id').first()
    )
    return etape.admin_id if etape else None


def peut_trancher(utilisateur, signalement):
    """
    L'administrateur du service tranche (question Q4) ; s'il avait lui-même
    marqué « résolu », c'est l'administrateur général : personne ne juge
    son propre travail.
    """
    if utilisateur.est_administrateur:
        return True
    return utilisateur.responsable_de(signalement) and resolu_par(signalement) != utilisateur.pk


def trancher_contestation(signalement, decision, motif, admin):
    """
    - confirmer : le problème n'était pas réglé ; le signalement est rouvert
      (nouveau délai) et chaque habitant qui l'a contesté gagne 10 points ;
      la page Transparence compte un faux « résolu » pour ce service ;
    - refuser : rien ne change, aucun point n'est retiré ; la résolution
      sera confirmée à la fin des 7 jours.
    """
    verifier_droits(signalement, admin)
    motif = (motif or '').strip()
    if decision not in DECISIONS_CONTESTATION:
        raise ActionRefusee("Décision inconnue.")
    if not motif:
        raise ActionRefusee("Expliquez votre décision : l'habitant la recevra.")
    if not peut_trancher(admin, signalement):
        raise ActionInterdite(
            "Vous avez marqué ce signalement « résolu » : la contestation est tranchée "
            "par l'administrateur général."
        )
    if decision == 'confirmer':
        if not signalement.conteste:
            raise ActionRefusee("Aucune contestation n'est en cours sur ce signalement.")
        return changer_statut(signalement, STATUT_EN_COURS, f"Faux « résolu » : {motif}", admin)

    with transaction.atomic():
        signalement = verrouiller(signalement)
        if not signalement.conteste:
            raise ActionRefusee("Aucune contestation n'est en cours sur ce signalement.")
        contestataires = verifications.clore_le_tour(signalement, False, admin, motif)
        signalement.save(update_fields=['conteste', 'date_modification'])
        journaliser(signalement, admin, 'contestation', f"Contestation refusée : {motif}")
        notifier(
            contestataires, Notification.VERIFICATION,
            f"Contestation non retenue : « {signalement.titre[:80]} »",
            message=f"Le service maintient que le problème est réglé. Motif : {motif}",
            signalement=signalement, sauf=admin,
        )
        verifications.confirmer_si_possible(signalement)
    return signalement.statut


def retenir_avis(signalement, verification_id, admin):
    """
    Lot 7 : un « non » arrivé comme simple avis convainc le service, qui
    en fait une contestation (la confirmation de la réparation est suspendue).
    """
    verifier_droits(signalement, admin)
    with transaction.atomic():
        signalement = verrouiller(signalement)
        if signalement.conteste:
            raise ActionRefusee("Une contestation est déjà en cours : tranchez-la.")
        try:
            v = verifications.avis_en_contestation(signalement, verification_id)
        except verifications.ReponseRefusee as e:
            raise ActionRefusee(str(e))
        journaliser(
            signalement, admin, 'contestation',
            f"Avis de {v.utilisateur.username} transformé en contestation",
        )
    return signalement


# ------------------------------------------
# Priorité et urgence (décidées par le service, jamais par le citoyen)
# ------------------------------------------

def modifier_priorite(signalement, priorite, urgence, admin):
    verifier_droits(signalement, admin)
    if priorite not in dict(PRIORITES):
        raise ActionRefusee("Priorité inconnue.")
    with transaction.atomic():
        signalement = verrouiller(signalement)
        if signalement.est_clos:
            raise ActionRefusee("Ce signalement est clos : rouvrez-le pour changer sa priorité.")
        if signalement.priorite == priorite and signalement.est_urgence == urgence:
            return signalement
        libelles = dict(PRIORITES)
        avant = f"{libelles.get(signalement.priorite)}{', urgent' if signalement.est_urgence else ''}"
        apres = f"{libelles[priorite]}{', urgent' if urgence else ''}"
        signalement.priorite = priorite
        signalement.est_urgence = urgence
        signalement.save(update_fields=['priorite', 'est_urgence', 'date_modification'])
        journaliser(signalement, admin, 'priorite', f"{avant} → {apres}")
    return signalement


# ------------------------------------------
# Signalement exemplaire (photo nette, position exacte, description utile)
# ------------------------------------------

def marquer_exemplaire(signalement, exemplaire, admin):
    """
    Le service juge le signalement exemplaire : +5 points pour l'auteur à la
    résolution (tout de suite s'il est déjà résolu). Le retirer n'est plus
    possible une fois le problème résolu : le bonus est versé.
    """
    verifier_droits(signalement, admin)
    with transaction.atomic():
        signalement = verrouiller(signalement)
        if signalement.est_exemplaire == exemplaire:
            return signalement
        if signalement.statut.code == STATUT_REJETE:
            raise ActionRefusee("Un signalement rejeté ne peut pas être jugé exemplaire.")
        if not exemplaire and signalement.statut.code == STATUT_RESOLU:
            raise ActionRefusee("Ce problème est résolu : son bonus « exemplaire » a déjà été versé.")
        signalement.est_exemplaire = exemplaire
        signalement.save(update_fields=['est_exemplaire', 'date_modification'])
        journaliser(
            signalement, admin, 'exemplaire',
            "Jugé exemplaire" if exemplaire else "N'est plus jugé exemplaire",
        )
        ajuster_points(signalement)
    return signalement


# ------------------------------------------
# Transfert vers un autre service (mauvaise catégorie)
# ------------------------------------------

def transferer(signalement, sous_categorie_id, motif, admin):
    verifier_droits(signalement, admin)
    motif = (motif or '').strip()
    if not motif:
        raise ActionRefusee("Expliquez pourquoi ce signalement change de service.")
    nouvelle = SousCategorie.objects.select_related('categorie').filter(pk=sous_categorie_id).first()
    if nouvelle is None:
        raise ActionRefusee("Choisissez la sous-catégorie qui correspond au problème.")

    with transaction.atomic():
        signalement = verrouiller(signalement)
        if signalement.est_clos:
            raise ActionRefusee("Ce signalement est clos : il ne peut plus changer de service.")
        if nouvelle.pk == signalement.sous_categorie_id:
            raise ActionRefusee("Le signalement est déjà dans cette sous-catégorie.")

        ancienne = signalement.sous_categorie
        change_de_service = ancienne.categorie_id != nouvelle.categorie_id
        signalement.sous_categorie = nouvelle
        # Nouveau délai, compté à partir de l'arrivée chez le nouveau service
        signalement.fixer_echeance()
        if change_de_service:
            signalement.priorite = nouvelle.priorite_defaut
            signalement.est_urgence = False
            # Le nouveau service choisit lui-même qui s'en occupe (lot 6)
            signalement.pris_en_charge_par = None
            signalement.pris_en_charge_le = None
            signalement.oublier_proposition()
        signalement.save()
        journaliser(
            signalement, admin, 'transfert',
            f"{ancienne.categorie.nom} › {ancienne.nom} → "
            f"{nouvelle.categorie.nom} › {nouvelle.nom}. {motif}",
        )

        if change_de_service:
            notifier(
                agents_du_service(nouvelle.categorie_id, signalement.quartier.commune.region_id), Notification.TRANSFERT,
                f"Signalement transféré à votre service : « {signalement.titre[:80]} »",
                message=f"Transféré par {ancienne.categorie.service or ancienne.categorie.nom}. {motif}",
                signalement=signalement, lien=lien_signalement(signalement, gestion=True),
                sauf=admin,
            )
            if signalement.utilisateur_id:
                notifier(
                    [signalement.utilisateur], Notification.TRANSFERT,
                    f"Votre signalement « {signalement.titre[:80]} » est confié à "
                    f"{nouvelle.categorie.service or nouvelle.categorie.nom}",
                    message=motif, signalement=signalement, sauf=admin,
                )
    return signalement


# ------------------------------------------
# Doublons
# ------------------------------------------

def marquer_doublon(signalement, original_id, admin):
    """
    Rejette un doublon et le relie au signalement d'origine. L'auteur et
    les soutiens du doublon deviennent des soutiens de l'original : ils
    suivront son traitement.
    """
    verifier_droits(signalement, admin)
    try:
        original_id = int(original_id)
    except (TypeError, ValueError):
        raise ActionRefusee("Indiquez le numéro du signalement d'origine.")
    if original_id == signalement.pk:
        raise ActionRefusee("Un signalement ne peut pas être le doublon de lui-même.")
    original = (
        Signalement.objects.select_related('statut').exclude(statut__code=STATUT_REJETE)
        .filter(pk=original_id).first()
    )
    if original is None:
        raise ActionRefusee(f"Le signalement n° {original_id} n'existe pas ou a été rejeté.")
    if original.doublon_de_id == signalement.pk:
        raise ActionRefusee("Ce signalement est lui-même marqué comme doublon de celui-ci.")

    motif = f"Doublon du signalement n° {original.pk} « {original.titre[:80]} »"
    with transaction.atomic():
        signalement = verrouiller(signalement)
        if not signalement.peut_passer_a(STATUT_REJETE):
            raise ActionRefusee(
                f"Un signalement « {signalement.statut.nom_statut} » ne peut pas être "
                f"marqué comme doublon."
            )
        # Auteur et soutiens : leur soutien passe sur l'original. Lot 7 : ceux
        # qui suivaient seulement suivent désormais l'original.
        personnes = suiveurs(signalement, avec_suivis=False)
        abonnes = [
            s.utilisateur for s in Suivi.objects.filter(signalement=signalement).select_related('utilisateur')
            if s.utilisateur_id not in {p.pk for p in personnes}
        ]
        # Lien vers l'original posé avant le rejet : un doublon ne compte pas
        # dans la fiabilité de son auteur
        signalement.doublon_de = original
        rejeter(signalement, motif, admin, type_action='doublon')
        for personne in personnes:
            if personne.pk != original.utilisateur_id:
                # Pas une confirmation : ne compte pas parmi les 5 récompensées
                Vote.objects.get_or_create(
                    utilisateur=personne, signalement=original, defaults={'par_doublon': True},
                )
        notifier(
            personnes, Notification.DOUBLON,
            f"Votre signalement « {signalement.titre[:80]} » était déjà signalé",
            message=(
                f"Ce problème avait déjà été signalé (n° {original.pk}). Votre signalement "
                "a été retiré du site et regroupé avec celui d'origine : vous en suivez "
                "maintenant le traitement. Pensez à regarder la carte et la liste des "
                "signalements avant d'en envoyer un nouveau."
            ),
            signalement=original, sauf=admin,
        )
        for abonne in abonnes:
            Suivi.objects.get_or_create(utilisateur=abonne, signalement=original)
        notifier(
            abonnes, Notification.DOUBLON,
            f"Le signalement que vous suiviez était un doublon du n° {original.pk}",
            message=f"Vous suivez maintenant le signalement d'origine « {original.titre[:80]} ».",
            signalement=original, sauf=admin, email=False,
        )
    return signalement


# ------------------------------------------
# Rejet et suppression
# ------------------------------------------

def rejeter(signalement, motif, admin, type_action='rejet'):
    """Rejet (dans une transaction, signalement verrouillé)."""
    statut_rejete = StatutSignalement.objects.get(code=STATUT_REJETE)
    journaliser(signalement, admin, type_action, motif)
    HistoriqueStatut.objects.create(
        signalement=signalement,
        ancien_statut=signalement.statut,
        nouveau_statut=statut_rejete,
        admin=admin,
        commentaire_admin=motif,
    )
    signalement.statut = statut_rejete
    signalement.date_resolution = None
    signalement.oublier_proposition()
    signalement.save()
    # Un rejet ne coûte aucun point, mais compte dans la fiabilité de l'auteur
    ajuster_points(signalement)


def moderer(signalement, action, motif, admin):
    """
    Rejette ou met à la corbeille un signalement invalide.
    La suppression est douce : le signalement reste restaurable depuis
    l'administration Django (filtre « Corbeille »), et son auteur voit
    le motif dans « Mes signalements ».
    """
    verifier_droits(signalement, admin)
    motif = (motif or '').strip()

    if action not in ACTIONS_MODERATION:
        raise ActionRefusee("Action de modération inconnue.")
    if not motif:
        raise ActionRefusee("Le motif est obligatoire.")

    with transaction.atomic():
        signalement = verrouiller(signalement)
        if action == 'suppression':
            journaliser(signalement, admin, 'suppression', motif)
            signalement.date_suppression = timezone.now()
            signalement.save(update_fields=['date_suppression', 'date_modification'])
            if signalement.utilisateur_id:
                notifier(
                    [signalement.utilisateur], Notification.SUPPRESSION,
                    f"Votre signalement « {signalement.titre[:80]} » a été retiré du site",
                    message=f"Motif : {motif}", signalement=None,
                    lien='/mes-signalements', sauf=admin,
                )
            # Faux ou abusif : pénalité, et ses points éventuels sont annulés
            ajuster_points(signalement)
            return

        if not signalement.peut_passer_a(STATUT_REJETE):
            raise ActionRefusee(
                f"Un signalement « {signalement.statut.nom_statut} » ne peut pas être "
                f"rejeté. S'il est résolu, rouvrez-le d'abord."
            )
        rejeter(signalement, motif, admin)
        if signalement.utilisateur_id:
            notifier(
                [signalement.utilisateur], Notification.REJET,
                f"Votre signalement « {signalement.titre[:80]} » n'a pas été retenu",
                message=f"Motif : {motif}", signalement=signalement, sauf=admin,
            )


# ------------------------------------------
# Commentaires
# ------------------------------------------

def masquer_commentaire(commentaire, masque, motif, admin):
    """
    Masque (ou rétablit) un commentaire. Chaque masquage est journalisé :
    on sait toujours qui a fait disparaître quel message, et pourquoi.
    """
    signalement = commentaire.signalement
    verifier_droits(signalement, admin)
    motif = (motif or '').strip()
    if masque and not motif:
        raise ActionRefusee("Indiquez pourquoi ce commentaire est masqué.")
    if commentaire.est_modere == masque:
        return commentaire
    with transaction.atomic():
        commentaire.est_modere = masque
        commentaire.save(update_fields=['est_modere'])
        extrait = commentaire.contenu[:120]
        journaliser(
            signalement, admin, 'masquage' if masque else 'affichage',
            f"Commentaire de {commentaire.utilisateur.username} : « {extrait} »"
            + (f". Motif : {motif}" if motif else ''),
        )
    return commentaire
