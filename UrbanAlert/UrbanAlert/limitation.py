# ==========================================
# LIMITATION DU NOMBRE DE TENTATIVES
# Protège contre le brute-force (connexion) et le spam
# (signalements anonymes, commentaires, emails).
#
# Les compteurs sont gardés dans le cache Django.
# En développement : cache mémoire local (par défaut).
# En production avec plusieurs processus : configurer un cache
# partagé (Redis ou base de données) dans CACHES.
# ==========================================

import hashlib

from django.core.cache import cache


def adresse_ip(request):
    """
    Adresse IP du client. Derrière un proxy (nginx), configurer le proxy
    pour transmettre la vraie IP dans REMOTE_ADDR : on ne fait jamais
    confiance à l'en-tête X-Forwarded-For, que le client peut falsifier.
    """
    return request.META.get('REMOTE_ADDR', 'inconnue')


def _cle(nom, identifiant):
    empreinte = hashlib.sha256(str(identifiant).encode()).hexdigest()[:32]
    return f'limitation:{nom}:{empreinte}'


def limite_atteinte(nom, identifiant, maximum):
    """True si `identifiant` a déjà atteint `maximum` actions pour `nom`."""
    return cache.get(_cle(nom, identifiant), 0) >= maximum


def compter(nom, identifiant, duree_secondes):
    """Ajoute une action au compteur. Le compteur expire après la durée."""
    cle = _cle(nom, identifiant)
    if cache.add(cle, 1, timeout=duree_secondes):
        return 1
    try:
        return cache.incr(cle)
    except ValueError:
        # La clé a expiré entre add() et incr()
        cache.set(cle, 1, timeout=duree_secondes)
        return 1


def reinitialiser(nom, identifiant):
    cache.delete(_cle(nom, identifiant))
