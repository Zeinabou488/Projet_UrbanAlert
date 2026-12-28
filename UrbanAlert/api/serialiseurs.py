# ==========================================
# SÉRIALISATION : modèles → dictionnaires JSON
# Une seule source pour la forme des données envoyées à Angular.
# Règle d'anonymat : l'auteur d'un signalement anonyme n'est jamais
# envoyé, ni au public ni aux agents des services. Seul l'administrateur
# général peut le voir (traitement des abus) : paramètre `identite`.
# Cela vaut aussi pour ses commentaires sur son propre signalement.
# ==========================================

from missions.models import ContributionMission
from missions.services import est_certifie, etat_mission, peut_gerer_mission, statut_certification
from points.services import NIVEAUX_VERIFIES, RANG_SIGNALEUR_VERIFIE, fiabilite, gagne_des_points, niveau_de
from signalements.models import PhotoSignalement, Signalement

LIBELLES_PRIORITE = dict(Signalement.PRIORITE_CHOICES)

# Sans niveau non plus : il pourrait aider à reconnaître l'auteur
AUTEUR_MASQUE = {'username': "Auteur du signalement", 'initiales': 'AS', 'photo': None, 'niveau': None}


def date_iso(valeur):
    return valeur.isoformat() if valeur else None


def url_fichier(fichier):
    return fichier.url if fichier else None


def initiales(nom):
    morceaux = [m for m in nom.replace('_', ' ').replace('.', ' ').split() if m]
    if not morceaux:
        return '?'
    if len(morceaux) == 1:
        return morceaux[0][:2].upper()
    return (morceaux[0][0] + morceaux[1][0]).upper()


# ------------------------------------------
# Comptes
# ------------------------------------------

def role_de(utilisateur):
    if utilisateur.is_superuser:
        return 'Administrateur'
    return utilisateur.role.nom if utilisateur.role_id else 'Citoyen'


def service_de(utilisateur):
    """Service d'un agent (catégorie qu'il traite), sinon None."""
    if not utilisateur.service_id:
        return None
    return categorie(utilisateur.service)


def niveau_public(utilisateur):
    """Niveau affiché à côté du nom (citoyens ayant déjà gagné des points)."""
    if utilisateur.points <= 0:
        return None
    n = niveau_de(utilisateur)
    return {
        'code': n['code'], 'nom': n['nom'], 'verifie': n['verifie'],
        # Lot 5 : la certification n'existe qu'à partir de Gardien (requête évitée sinon)
        'certifie': n['rang'] >= RANG_SIGNALEUR_VERIFIE and est_certifie(utilisateur),
    }


def utilisateur_public(utilisateur):
    """Ce que tout le monde peut voir d'un compte (commentaires...)."""
    return {
        'username': utilisateur.username,
        'initiales': initiales(utilisateur.username),
        'photo': url_fichier(utilisateur.photo_profil),
        'niveau': niveau_public(utilisateur),
        # Lot 7 : le nom mène à son profil public (habitants qui l'ont laissé public)
        'profil': utilisateur.profil_public and gagne_des_points(utilisateur),
    }


def utilisateur_session(utilisateur):
    """Le compte connecté, tel qu'il se voit lui-même."""
    return {
        'id': utilisateur.pk,
        'username': utilisateur.username,
        'email': utilisateur.email,
        'nouvel_email': utilisateur.nouvel_email or '',
        'telephone': utilisateur.telephone or '',
        'telephone_verifie': utilisateur.telephone_verifie,
        'photo': url_fichier(utilisateur.photo_profil),
        'initiales': initiales(utilisateur.username),
        'role': role_de(utilisateur),
        'est_gestionnaire': utilisateur.est_gestionnaire,
        'est_agent': utilisateur.est_agent,
        # Lot 6 : administrateur d'un service, membre d'un service (agent ou
        # administrateur), responsable (administrateur de service ou général)
        'est_admin_service': utilisateur.est_admin_service,
        'est_membre_service': utilisateur.est_membre_service,
        'est_responsable': utilisateur.est_responsable,
        'est_administrateur': utilisateur.est_administrateur,
        'est_superutilisateur': utilisateur.is_superuser,
        'prenom': utilisateur.first_name,
        'nom': utilisateur.last_name,
        'mot_de_passe_provisoire': utilisateur.mot_de_passe_provisoire,
        'service': service_de(utilisateur),
        'recevoir_emails': utilisateur.recevoir_emails,
        'profil_public': utilisateur.profil_public,
        'notifications_non_lues': utilisateur.notifications.filter(lue=False).count(),
        'date_creation': date_iso(utilisateur.date_creation),
        # Points et niveau : citoyens seulement (les services n'en gagnent pas)
        'gagne_des_points': gagne_des_points(utilisateur),
        'points': utilisateur.points,
        'niveau': niveau_de(utilisateur),
        # Lot 5 : aucune, demandee, certifie, suspendue, refusee ou retiree
        'certification': statut_certification(utilisateur) if gagne_des_points(utilisateur) else None,
    }


def utilisateur_gestion(utilisateur):
    """Fiche d'un compte dans l'espace d'administration."""
    return {
        'id': utilisateur.pk,
        'username': utilisateur.username,
        'email': utilisateur.email,
        'telephone': utilisateur.telephone or '',
        'telephone_verifie': utilisateur.telephone_verifie,
        'photo': url_fichier(utilisateur.photo_profil),
        'initiales': initiales(utilisateur.username),
        'role': role_de(utilisateur),
        'role_id': utilisateur.role_id,
        'service': service_de(utilisateur),
        'est_agent': utilisateur.est_agent,
        'est_admin_service': utilisateur.est_admin_service,
        'est_administrateur': utilisateur.est_administrateur,
        'prenom': utilisateur.first_name,
        'nom': utilisateur.last_name,
        'quartier': (
            {'id': utilisateur.quartier_id, 'nom': utilisateur.quartier.nom}
            if utilisateur.quartier_id else None
        ),
        'mot_de_passe_provisoire': utilisateur.mot_de_passe_provisoire,
        'est_superutilisateur': utilisateur.is_superuser,
        'est_actif': utilisateur.is_active,
        'email_verifie': utilisateur.email_verifie,
        'date_creation': date_iso(utilisateur.date_creation),
        'derniere_connexion': date_iso(utilisateur.last_login),
        'nb_signalements': getattr(utilisateur, 'nb_signalements', None),
    }


# ------------------------------------------
# Référentiels
# ------------------------------------------

def statut(s):
    return {'code': s.code, 'libelle': s.nom_statut} if s else None


def priorite(code):
    return {'code': code, 'libelle': LIBELLES_PRIORITE.get(code, code)}


def region(r):
    """Lot 11 : une région et la position de son chef-lieu."""
    return {'id': r.pk, 'nom': r.nom, 'lat': float(r.latitude), 'lng': float(r.longitude)}


def categorie(c):
    return {
        'id': c.pk, 'nom': c.nom, 'couleur': c.couleur, 'icone': c.icone,
        'service': c.service,
    }


def sous_categorie(sc):
    return {
        'id': sc.pk,
        'nom': sc.nom,
        'description': sc.description or '',
        'delai_jours': sc.delai_jours,
        'priorite_defaut': sc.priorite_defaut,
        'sensible': sc.sensible,
        'sans_reparation': sc.sans_reparation,
        'active': sc.active,
    }


# ------------------------------------------
# Signalements
# ------------------------------------------

def photos_du(signalement, moment=None):
    # photos préchargées (prefetch_related) : aucune requête en plus
    photos = list(signalement.photos.all())
    if moment:
        photos = [p for p in photos if p.moment == moment]
    return photos


def premiere_photo(signalement):
    photos = photos_du(signalement, PhotoSignalement.MOMENT_AVANT) or photos_du(signalement)
    return photos[0].fichier.url if photos else None


def auteur(signalement, identite):
    """Auteur affiché : jamais celui d'un signalement anonyme (sauf `identite`)."""
    if signalement.utilisateur_id is None:
        return None
    if signalement.est_anonyme and not identite:
        return None
    return utilisateur_public(signalement.utilisateur)


def resume_signalement(s, identite=False):
    """Carte d'un signalement dans une liste."""
    sous_cat = s.sous_categorie
    return {
        'id': s.pk,
        'titre': s.titre,
        'extrait': s.description[:180],
        'statut': statut(s.statut),
        'priorite': priorite(s.priorite),
        # Le badge urgence ne reste affiché que tant que le problème est ouvert
        'urgence': s.urgence_active,
        'categorie': categorie(sous_cat.categorie),
        'sous_categorie': {
            'id': sous_cat.pk, 'nom': sous_cat.nom, 'sensible': sous_cat.sensible,
            'sans_reparation': sous_cat.sans_reparation,
        },
        'region': {'id': s.quartier.commune.region_id, 'nom': s.quartier.commune.region.nom},
        'commune': {'id': s.quartier.commune_id, 'nom': s.quartier.commune.nom},
        'quartier': {'id': s.quartier_id, 'nom': s.quartier.nom},
        'adresse': s.adresse_manuelle or '',
        'position': (
            {'lat': float(s.latitude), 'lng': float(s.longitude)}
            if s.latitude is not None else None
        ),
        'nb_votes': getattr(s, 'nb_votes', 0),
        'nb_commentaires': getattr(s, 'nb_commentaires', 0),
        'photo': premiere_photo(s),
        'resolu_avec_photo': bool(photos_du(s, PhotoSignalement.MOMENT_APRES)),
        'anonyme': s.est_anonyme or s.utilisateur_id is None,
        'auteur': auteur(s, identite),
        'echeance': date_iso(s.date_echeance),
        'en_retard': s.en_retard,
        'date_creation': date_iso(s.date_creation),
        'date_modification': date_iso(s.date_modification),
        'date_resolution': date_iso(s.date_resolution),
        # Vérification par les habitants (lot 3)
        'conteste': s.conteste,
        'confirme': s.date_confirmation is not None,
        # Lot 6 : dernière venue d'une équipe sur place (sans le nom de l'agent)
        'sur_place_le': date_iso(s.sur_place_le),
    }


def membre_service(utilisateur):
    """Membre d'un service tel que ses collègues le voient (lot 6)."""
    nom = utilisateur.get_full_name().strip() or utilisateur.username
    return {
        'id': utilisateur.pk,
        'nom': nom,
        'username': utilisateur.username,
        'initiales': initiales(nom),
        'photo': url_fichier(utilisateur.photo_profil),
        'est_admin_service': utilisateur.est_admin_service,
    }


def prise_en_charge(s):
    """Qui s'occupe du dossier, et depuis quand (espace de gestion, lot 6)."""
    if s.pris_en_charge_par_id is None:
        return None
    return {**membre_service(s.pris_en_charge_par), 'depuis': date_iso(s.pris_en_charge_le)}


def proposition(s):
    """Lot 6 bis : dossier proposé à un agent, qui n'a pas encore répondu."""
    if s.propose_a_id is None:
        return None
    return {
        **membre_service(s.propose_a),
        'par': (s.propose_par.get_full_name().strip() or s.propose_par.username) if s.propose_par_id else None,
        'le': date_iso(s.propose_le),
    }


def refus(s):
    """Lot 6 bis : dossier libre refusé par un agent, en attente de la décision de l'administrateur."""
    if s.refuse_par_id is None:
        return None
    return {**membre_service(s.refuse_par), 'le': date_iso(s.refuse_le), 'motif': s.motif_refus}


def note_interne(n, utilisateur):
    """Note interne d'un dossier (lot 6 bis), avec ce que ce compte peut en faire."""
    from moderation.notes import peut_modifier_note, peut_supprimer_note
    return {
        'id': n.pk,
        'auteur': membre_service(n.auteur) if n.auteur_id else None,
        'texte': n.texte,
        'date': date_iso(n.date),
        'modifiee_le': date_iso(n.modifiee_le) if n.modifiee_le else None,
        'peut_modifier': peut_modifier_note(utilisateur, n),
        'peut_supprimer': peut_supprimer_note(utilisateur, n),
    }


def reponse_type(r):
    return {
        'id': r.pk,
        'usage': r.usage,
        'titre': r.titre,
        'texte': r.texte,
        'fournie': r.fournie,
        'ordre': r.ordre,
    }


def auteur_verifie(s):
    """
    Auteur « signaleur vérifié » (Gardien du quartier et au-delà) : son
    signalement passe en tête de la file (lot 6). Jamais pour un anonyme.
    """
    return bool(
        s.utilisateur_id and not s.est_anonyme and s.utilisateur.niveau in NIVEAUX_VERIFIES
    )


def point_carte(s):
    """Version légère pour la carte (des centaines de points)."""
    return {
        'id': s.pk,
        'titre': s.titre,
        'statut': s.statut.code,
        'urgence': s.urgence_active,
        'categorie_id': s.sous_categorie.categorie_id,
        'couleur': s.sous_categorie.categorie.couleur,
        'region': s.quartier.commune.region.nom,
        'commune': s.quartier.commune.nom,
        'quartier': s.quartier.nom,
        'nb_votes': getattr(s, 'nb_votes', 0),
        'date_creation': date_iso(s.date_creation),
        'lat': float(s.latitude),
        'lng': float(s.longitude),
    }


def point_gestion(s, utilisateur):
    """Point de la carte de gestion : en plus, priorité, retard et droit d'agir."""
    return {
        **point_carte(s),
        'priorite': s.priorite,
        'en_retard': s.en_retard,
        'echeance': date_iso(s.date_echeance),
        'sous_categorie': s.sous_categorie.nom,
        'peut_agir': utilisateur.peut_traiter(s),
    }


def etape_historique(h, gestion=False):
    return {
        'id': h.pk,
        'date': date_iso(h.date_changement),
        'ancien': statut(h.ancien_statut),
        'nouveau': statut(h.nouveau_statut),
        'note': h.commentaire_admin or '',
        # Le public voit le service, pas le nom de l'agent
        'par': (h.admin.username if h.admin_id else None) if gestion else None,
    }


def equipe_de(utilisateur):
    """
    Lot 7 : badge d'un compte de service ou de l'administration à côté de
    son nom (commentaires), pour qu'on sache que c'est le service qui parle.
    """
    if utilisateur.est_administrateur:
        return "Administration UrbanAlert"
    if not utilisateur.est_membre_service:
        return None
    service = utilisateur.service.service or utilisateur.service.nom
    return f"{service} · {'administrateur' if utilisateur.est_admin_service else 'agent'}"


def commentaire(c, utilisateur, signalement=None, gestion=False, identite=False):
    """
    Commentaire. Si l'auteur d'un signalement anonyme le commente, il
    apparaît comme « Auteur du signalement » : son nom ne doit pas
    trahir son anonymat.
    """
    signalement = signalement or c.signalement
    de_l_auteur = c.utilisateur_id == signalement.utilisateur_id
    if de_l_auteur and signalement.est_anonyme and not identite:
        auteur_affiche = AUTEUR_MASQUE
    else:
        auteur_affiche = utilisateur_public(c.utilisateur)
    donnees = {
        'id': c.pk,
        'auteur': auteur_affiche,
        'de_l_auteur': de_l_auteur,
        'equipe': equipe_de(c.utilisateur),
        'contenu': c.contenu,
        'date': date_iso(c.date_commentaire),
        'est_a_moi': utilisateur.is_authenticated and c.utilisateur_id == utilisateur.pk,
    }
    if gestion:
        donnees['masque'] = c.est_modere
    return donnees


def photo(p):
    return {'id': p.pk, 'url': p.fichier.url, 'moment': p.moment, 'date': date_iso(p.date_upload)}


def detail_signalement(s, utilisateur, gestion=False, identite=False):
    """
    Page complète d'un signalement.
    - gestion : le compte traite ce signalement (commentaires masqués visibles,
      nom des agents dans l'historique)
    - identite : l'administrateur général voit l'auteur d'un signalement anonyme
    """
    commentaires = s.commentaires.select_related(
        'utilisateur__role', 'utilisateur__service'
    ).order_by('date_commentaire')
    if not gestion:
        commentaires = commentaires.filter(est_modere=False)
    historique = s.historiques.select_related(
        'ancien_statut', 'nouveau_statut', 'admin'
    ).order_by('date_changement')

    delai = None
    if s.date_resolution:
        delai = max((s.date_resolution - s.date_creation).days, 0)

    original = s.doublon_de
    return {
        **resume_signalement(s, identite),
        'description': s.description,
        'est_clos': s.est_clos,
        'delai_resolution_jours': delai,
        'delai_cible_jours': s.sous_categorie.delai_jours,
        'photos': [photo(p) for p in photos_du(s, PhotoSignalement.MOMENT_AVANT)],
        'photos_apres': [photo(p) for p in photos_du(s, PhotoSignalement.MOMENT_APRES)],
        'doublon_de': {'id': original.pk, 'titre': original.titre} if original else None,
        'est_exemplaire': s.est_exemplaire,
        'verification': verification_publique(s, utilisateur),
        # Lot 4 bis : cause du dégât, vidéo, réponses du service
        'cause': cause_degat(s, utilisateur, gestion),
        'video': video(s, utilisateur, gestion),
        'reponses_service': reponses_service(s, gestion),
        # Lot 5 : mission pour laquelle il a été envoyé
        'mission': contribution_mission(s, utilisateur, gestion),
        'historique': [etape_historique(h, gestion) for h in historique],
        'commentaires': [
            commentaire(c, utilisateur, s, gestion, identite) for c in commentaires
        ],
    }


# ------------------------------------------
# Lot 4 bis : dégâts causés par un tiers
# ------------------------------------------

def contribution_mission(s, utilisateur, gestion=False):
    """
    Lot 5 : mission du signalement. Le public ne la voit qu'une fois le
    signalement validé ; l'auteur et le service voient aussi l'examen en cours
    ou le refus (avec son motif).
    """
    try:
        c = s.contribution_mission
    except ContributionMission.DoesNotExist:
        return None
    m = c.mission
    proche = gestion or est_auteur_de(s, utilisateur)
    if not proche and c.etat != ContributionMission.VALIDEE:
        return None
    resultat = {'code': m.code, 'titre': m.titre}
    if proche:
        resultat |= {
            'etat': c.etat,
            'etat_libelle': c.get_etat_display(),
            'bonus': c.bonus,
            'motif_refus': c.motif_refus,
            'date_decision': date_iso(c.date_decision),
        }
    if gestion:
        validees = m.contributions.filter(etat=ContributionMission.VALIDEE).count()
        resultat |= {
            'id': c.pk,
            'mission_id': m.pk,
            'decidee_par': c.decidee_par.username if c.decidee_par_id else None,
            'objectif': m.objectif,
            'validees': validees,
            'etat_mission': etat_mission(m, validees),
            'peut_decider': c.etat == ContributionMission.A_VALIDER and peut_gerer_mission(utilisateur, m),
        }
    return resultat


def est_auteur_de(s, utilisateur):
    return utilisateur.is_authenticated and s.utilisateur_id == utilisateur.pk


def cause_degat(s, utilisateur, gestion=False):
    """
    « Je sais ce qui a causé ce dégât ». Le public voit le type de véhicule et
    l'issue (responsable identifié, réparation payée) ; la plaque, la date et
    le récit restent à l'auteur et au service ; le suivi, au service.
    """
    c = getattr(s, 'cause', None)
    if c is None:
        return None
    donnees = {
        'vehicule': c.vehicule,
        'vehicule_libelle': c.get_vehicule_display(),
        'responsable_identifie': c.responsable_identifie,
        'vehicule_immobilise': c.vehicule_immobilise,
        'reparation_payee': c.reparation_payee,
        'prive': None,
        'suivi': None,
    }
    if gestion or est_auteur_de(s, utilisateur):
        donnees['prive'] = {'plaque': c.plaque, 'date_faits': date_iso(c.date_faits), 'recit': c.recit}
    if gestion:
        donnees['suivi'] = {
            'proces_verbal': c.proces_verbal,
            'montant_prejudice': c.montant_prejudice,
            'note': c.note_suivi,
            'date_identification': date_iso(c.date_identification),
            'identifie_par': c.identifie_par.username if c.identifie_par else None,
            'date_suivi': date_iso(c.date_suivi),
            'suivi_par': c.suivi_par.username if c.suivi_par else None,
        }
    return donnees


def video(s, utilisateur, gestion=False):
    """Vidéo : publique une fois validée par le service ; avant, seuls l'auteur et le service la voient."""
    v = getattr(s, 'video', None)
    if v is None or not (v.publique or gestion or est_auteur_de(s, utilisateur)):
        return None
    return {
        'url': f'/api/signalements/{s.pk}/video/',
        'type': v.type_mime,
        'duree': v.duree,
        'taille': v.taille,
        'publique': v.publique,
        'date_validation': date_iso(v.date_validation),
    }


def reponses_service(s, gestion=False):
    """Réponses officielles du service (les masquées : pour le service seulement)."""
    reponses = s.reponses_service.select_related('auteur', 'masquee_par')
    if not gestion:
        reponses = reponses.filter(masquee=False)
    service = s.sous_categorie.categorie.service or s.sous_categorie.categorie.nom
    return [
        {
            'id': r.pk,
            'texte': r.texte,
            'date': date_iso(r.date),
            'service': service,
            'auteur': (r.auteur.username if r.auteur else None) if gestion else None,
            'masquee': r.masquee,
            'motif_masquage': r.motif_masquage if gestion else '',
        }
        for r in reponses
    ]


# ------------------------------------------
# Points
# ------------------------------------------

def mouvement_points(m):
    """Une ligne de l'historique des points."""
    lien = None
    if m.signalement_id and m.signalement.date_suppression is None:
        lien = m.signalement_id
    return {
        'id': m.pk,
        'date': date_iso(m.date),
        'points': m.points,
        'motif': m.motif,
        'nature': m.nature,
        'libelle': m.libelle,
        'signalement': lien,
    }


def fiabilite_de(utilisateur):
    """Part de signalements fondés, avec ce qu'il faut pour l'expliquer."""
    return {
        'pourcentage': fiabilite(utilisateur.nb_resolus, utilisateur.nb_juges),
        'resolus': utilisateur.nb_resolus,
        'juges': utilisateur.nb_juges,
    }


# ------------------------------------------
# Vérification de la réparation par les habitants (lot 3)
# ------------------------------------------

def verification_publique(s, utilisateur):
    """Bloc « Est-ce vraiment réparé ? » d'un signalement résolu (None sinon)."""
    from interactions import verifications as v
    from interactions.models import Verification
    from points.services import bareme_au

    if not v.est_resolu(s):
        return None
    reponses = list(v.tour(s))
    connecte = utilisateur.is_authenticated
    ma = next((r for r in reponses if connecte and r.utilisateur_id == utilisateur.pk), None)
    ids = v.invites(s) if connecte else []
    peut_repondre = connecte and v.raison_de_refus(s, utilisateur, ids) is None
    regle = v.regle_du_non(utilisateur) if peut_repondre else None
    return {
        'etat': 'confirmee' if s.date_confirmation else 'contestee' if s.conteste else 'en_cours',
        'fin': date_iso(v.fin_verification(s)),
        'confirmee_le': date_iso(s.date_confirmation),
        'oui': sum(r.reponse == Verification.OUI for r in reponses),
        'non': sum(r.reponse == Verification.NON for r in reponses),
        'ma_reponse': {
            'reponse': ma.reponse, 'date': date_iso(ma.date), 'etat': ma.etat,
            'avec_photo': bool(ma.photo), 'note': ma.note,
            'simple_avis': ma.simple_avis,
            'motif_decision': ma.motif_decision if ma.decide_par_id else '',
        } if ma else None,
        'peut_repondre': peut_repondre,
        # Lot 7 : « non » encadré
        'regle_non': {
            'mode': regle['mode'], 'jusqu_au': date_iso(regle['jusqu_au']),
            'rayon_m': v.RAYON_NON_M,
            'motifs': [{'code': c, 'libelle': l} for c, l in Verification.MOTIFS_NON],
        } if regle else None,
        'invite': connecte and utilisateur.pk in ids,
        'est_auteur': connecte and s.utilisateur_id == utilisateur.pk,
        'points_photo': bareme_au()['verification'],
    }


def historique_des_non(utilisateur):
    from interactions.verifications import historique_des_non as historique
    return historique(utilisateur)


def verification_gestion(v, signalement, identite):
    """Une réponse d'habitant, vue par le service (photos comprises)."""
    masque = (
        v.utilisateur_id == signalement.utilisateur_id and signalement.est_anonyme and not identite
    )
    return {
        'id': v.pk,
        'utilisateur': AUTEUR_MASQUE if masque else utilisateur_public(v.utilisateur),
        'est_auteur': v.utilisateur_id == signalement.utilisateur_id,
        'reponse': v.reponse,
        'photo': url_fichier(v.photo) if v.photo else None,
        'commentaire': v.commentaire,
        'note': v.note,
        'etat': v.etat,
        'date': date_iso(v.date),
        'tour_actuel': v.resolution_du == signalement.date_resolution,
        # Lot 7 : « non » encadré (motif, distance vérifiée, simple avis, historique)
        'motif_non': v.get_motif_non_display() if v.motif_non else '',
        'distance_m': v.distance_m,
        'simple_avis': v.simple_avis,
        'historique': historique_des_non(v.utilisateur) if v.reponse == 'non' else None,
        'decision': {
            'par': v.decide_par.username if v.decide_par_id else None,
            'date': date_iso(v.date_decision),
            'motif': v.motif_decision,
        } if v.date_decision else None,
    }
