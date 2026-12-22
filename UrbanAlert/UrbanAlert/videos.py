# ==========================================
# VALIDATION DES VIDÉOS (lot 4 bis)
# Vidéo jointe à un signalement : celle de l'appareil photo d'un téléphone
# (MP4, MOV ou 3GP), 60 secondes et 45 Mo au plus.
#
# Le fichier est lu sans programme extérieur : on parcourt les « boîtes »
# du format MP4 (ISO BMFF) pour trouver la durée. Les métadonnées (date,
# modèle du téléphone, POSITION GPS) sont effacées sur place : leurs
# boîtes deviennent des boîtes « free » remplies de zéros, de même taille,
# pour que la vidéo reste lisible sans être réencodée.
# ==========================================

import struct
import uuid

from django.core.exceptions import ValidationError

DUREE_MAX_S = 60
TAILLE_MAX_MO = 45
# Tolérance : un téléphone qui s'arrête à « 60 s » enregistre parfois 60,4 s
MARGE_DUREE_S = 1

# Marques « ftyp » : QuickTime (iPhone) et 3GP (anciens Android) ; tout le reste est du MP4
TYPES = {
    'mov': ('video/quicktime', '.mov'),
    '3gp': ('video/3gpp', '.3gp'),
    'mp4': ('video/mp4', '.mp4'),
}
# Boîtes de métadonnées effacées (dans « moov » et dans chaque piste « trak »)
METADONNEES = {b'udta', b'meta', b'uuid'}
CONTENEURS = {b'moov', b'trak'}
PROFONDEUR_MAX = 4


class VideoInvalide(ValidationError):
    pass


def boites(fichier, debut, fin):
    """Boîtes (type, position, taille, position du contenu) entre `debut` et `fin`."""
    position = debut
    while position + 8 <= fin:
        fichier.seek(position)
        entete = fichier.read(8)
        if len(entete) < 8:
            return
        taille, nature = struct.unpack('>I4s', entete)
        contenu = position + 8
        if taille == 1:
            grande = fichier.read(8)
            if len(grande) < 8:
                return
            taille = struct.unpack('>Q', grande)[0]
            contenu = position + 16
        elif taille == 0:
            taille = fin - position
        if taille < contenu - position or position + taille > fin:
            raise VideoInvalide("Vidéo illisible ou incomplète. Envoyez le fichier enregistré par le téléphone.")
        yield nature, position, taille, contenu
        position += taille


def duree_mvhd(fichier, contenu):
    """Durée en secondes lue dans la boîte « mvhd » (en-tête de la vidéo)."""
    fichier.seek(contenu)
    version = fichier.read(1)
    if not version:
        raise VideoInvalide("Vidéo illisible.")
    if version[0] == 1:
        fichier.seek(contenu + 20)
        echelle, duree = struct.unpack('>IQ', fichier.read(12))
    else:
        fichier.seek(contenu + 12)
        echelle, duree = struct.unpack('>II', fichier.read(8))
    if not echelle:
        raise VideoInvalide("Vidéo illisible : durée inconnue.")
    return duree / echelle


def analyser(fichier, taille_fichier):
    """
    Retourne (type, durée en secondes, zones de métadonnées à effacer).
    Refuse ce qui n'est pas une vidéo MP4 / MOV / 3GP.
    """
    fichier.seek(0)
    debut = fichier.read(12)
    if len(debut) < 12 or debut[4:8] != b'ftyp':
        raise VideoInvalide(
            "Ce fichier n'est pas une vidéo acceptée. Envoyez la vidéo enregistrée par "
            "le téléphone (MP4 ou MOV)."
        )
    marque = debut[8:12]
    if marque == b'qt  ':
        genre = 'mov'
    elif marque.startswith(b'3g'):
        genre = '3gp'
    else:
        genre = 'mp4'

    duree = None
    a_effacer = []

    def parcourir(debut_zone, fin_zone, profondeur):
        nonlocal duree
        for nature, position, taille, contenu in boites(fichier, debut_zone, fin_zone):
            if nature == b'mvhd' and duree is None:
                duree = duree_mvhd(fichier, contenu)
            elif nature in METADONNEES and profondeur > 0:
                a_effacer.append((position, taille, contenu))
            elif nature in CONTENEURS and profondeur < PROFONDEUR_MAX:
                parcourir(contenu, position + taille, profondeur + 1)

    for nature, position, taille, contenu in boites(fichier, 0, taille_fichier):
        if nature == b'moov':
            parcourir(contenu, position + taille, 1)
        elif nature in (b'udta', b'meta', b'uuid'):
            a_effacer.append((position, taille, contenu))
    if duree is None:
        raise VideoInvalide("Vidéo illisible : elle ne contient pas d'en-tête. Envoyez le fichier d'origine.")
    return genre, duree, a_effacer


def effacer(fichier, zones):
    """Chaque boîte de métadonnées devient une boîte « free » remplie de zéros (même taille)."""
    for position, taille, contenu in zones:
        fichier.seek(position + 4)
        fichier.write(b'free')
        fichier.seek(contenu)
        reste = position + taille - contenu
        while reste > 0:
            morceau = min(reste, 64 * 1024)
            fichier.write(b'\0' * morceau)
            reste -= morceau
    # Un gros envoi est un fichier temporaire que Django déplace ensuite :
    # tout doit être écrit sur le disque avant
    if hasattr(fichier, 'flush'):
        fichier.flush()
    fichier.seek(0)


def valider_video(fichier):
    """
    Contrôle une vidéo envoyée et la prépare à l'enregistrement.
    Retourne (fichier renommé, type MIME, taille, durée en secondes).
    """
    if fichier.size > TAILLE_MAX_MO * 1024 * 1024:
        raise VideoInvalide(
            f"Vidéo trop lourde ({fichier.size / 1024 / 1024:.0f} Mo). Taille maximale : "
            f"{TAILLE_MAX_MO} Mo (une minute filmée en qualité normale)."
        )
    genre, duree, zones = analyser(fichier, fichier.size)
    if duree > DUREE_MAX_S + MARGE_DUREE_S:
        raise VideoInvalide(
            f"Vidéo trop longue ({round(duree)} secondes). Durée maximale : {DUREE_MAX_S} secondes."
        )
    if duree <= 0:
        raise VideoInvalide("Vidéo vide.")
    # Le fichier envoyé (en mémoire ou fichier temporaire) est modifiable sur place
    effacer(fichier.file if hasattr(fichier, 'file') else fichier, zones)
    type_mime, extension = TYPES[genre]
    # Nom aléatoire : le nom d'origine peut contenir des informations personnelles
    fichier.name = f"{uuid.uuid4().hex}{extension}"
    fichier.content_type = type_mime
    return fichier, type_mime, fichier.size, round(duree, 1)
