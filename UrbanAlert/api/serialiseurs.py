# ==========================================
# SÉRIALISATION : modèles → dictionnaires JSON
# Une seule source pour la forme des données envoyées à Angular.
# Règle d'anonymat : l'auteur d'un signalement anonyme n'est jamais
# envoyé au public, seulement aux modérateurs (avec la mention).
# ==========================================

from signalements.models import Signalement

LIBELLES_PRIORITE = dict(Signalement.PRIORITE_CHOICES)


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


def utilisateur_public(utilisateur):
    """Ce que tout le monde peut voir d'un compte (commentaires...)."""
    return {
        'username': utilisateur.username,
        'initiales': initiales(utilisateur.username),
        'photo': url_fichier(utilisateur.photo_profil),
    }


def utilisateur_session(utilisateur):
    """Le compte connecté, tel qu'il se voit lui-même."""
    return {
        'id': utilisateur.pk,
        'username': utilisateur.username,
        'email': utilisateur.email,
        'telephone': utilisateur.telephone or '',
        'photo': url_fichier(utilisateur.photo_profil),
        'initiales': initiales(utilisateur.username),
        'role': role_de(utilisateur),
        'est_moderateur': utilisateur.est_moderateur,
        'est_administrateur': utilisateur.est_administrateur,
        'est_superutilisateur': utilisateur.is_superuser,
        'date_creation': date_iso(utilisateur.date_creation),
    }


def utilisateur_gestion(utilisateur):
    """Fiche d'un compte dans l'espace d'administration."""
    return {
        **utilisateur_session(utilisateur),
        'role_id': utilisateur.role_id,
        'est_actif': utilisateur.is_active,
        'email_verifie': utilisateur.email_verifie,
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


def categorie(c):
    return {'id': c.pk, 'nom': c.nom, 'couleur': c.couleur, 'icone': c.icone}


# ------------------------------------------
# Signalements
# ------------------------------------------

def premiere_photo(signalement):
    # photos préchargées (prefetch_related) : aucune requête en plus
    photos = list(signalement.photos.all())
    return photos[0].fichier.url if photos else None


def auteur(signalement, gestion):
    """Auteur affiché : masqué au public si le signalement est anonyme."""
    if signalement.utilisateur_id is None:
        return None
    if signalement.est_anonyme and not gestion:
        return None
    return utilisateur_public(signalement.utilisateur)


def resume_signalement(s, gestion=False):
    """Carte d'un signalement dans une liste."""
    sous_categorie = s.sous_categorie
    return {
        'id': s.pk,
        'titre': s.titre,
        'extrait': s.description[:180],
        'statut': statut(s.statut),
        'priorite': priorite(s.priorite),
        # Le badge urgence ne reste affiché que tant que le problème est ouvert
        'urgence': s.urgence_active,
        'categorie': categorie(sous_categorie.categorie),
        'sous_categorie': {'id': sous_categorie.pk, 'nom': sous_categorie.nom},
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
        'anonyme': s.est_anonyme or s.utilisateur_id is None,
        'auteur': auteur(s, gestion),
        'date_creation': date_iso(s.date_creation),
        'date_modification': date_iso(s.date_modification),
    }


def point_carte(s):
    """Version légère pour la carte (des centaines de points)."""
    return {
        'id': s.pk,
        'titre': s.titre,
        'statut': s.statut.code,
        'urgence': s.urgence_active,
        'categorie_id': s.sous_categorie.categorie_id,
        'couleur': s.sous_categorie.categorie.couleur,
        'commune': s.quartier.commune.nom,
        'quartier': s.quartier.nom,
        'nb_votes': getattr(s, 'nb_votes', 0),
        'date_creation': date_iso(s.date_creation),
        'lat': float(s.latitude),
        'lng': float(s.longitude),
    }


def etape_historique(h, gestion=False):
    return {
        'id': h.pk,
        'date': date_iso(h.date_changement),
        'ancien': statut(h.ancien_statut),
        'nouveau': statut(h.nouveau_statut),
        'note': h.commentaire_admin or '',
        # Le public voit « l'équipe de modération », pas le nom de l'agent
        'par': (h.admin.username if h.admin_id else None) if gestion else None,
    }


def commentaire(c, utilisateur, gestion=False):
    donnees = {
        'id': c.pk,
        'auteur': utilisateur_public(c.utilisateur),
        'contenu': c.contenu,
        'date': date_iso(c.date_commentaire),
        'est_a_moi': utilisateur.is_authenticated and c.utilisateur_id == utilisateur.pk,
    }
    if gestion:
        donnees['masque'] = c.est_modere
    return donnees


def detail_signalement(s, utilisateur, gestion=False):
    """Page complète d'un signalement."""
    commentaires = s.commentaires.select_related('utilisateur').order_by('date_commentaire')
    if not gestion:
        commentaires = commentaires.filter(est_modere=False)
    historique = s.historiques.select_related(
        'ancien_statut', 'nouveau_statut', 'admin'
    ).order_by('date_changement')

    delai = None
    if s.date_resolution:
        delai = max((s.date_resolution - s.date_creation).days, 0)

    return {
        **resume_signalement(s, gestion),
        'description': s.description,
        'est_clos': s.est_clos,
        'date_resolution': date_iso(s.date_resolution),
        'delai_resolution_jours': delai,
        'photos': [
            {'id': p.pk, 'url': p.fichier.url} for p in s.photos.all()
        ],
        'historique': [etape_historique(h, gestion) for h in historique],
        'commentaires': [commentaire(c, utilisateur, gestion) for c in commentaires],
    }
