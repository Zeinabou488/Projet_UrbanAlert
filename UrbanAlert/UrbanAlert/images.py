# ==========================================
# VALIDATION ET OPTIMISATION DES IMAGES
# Utilisé pour les photos de signalement et de profil.
# ==========================================

import io
import uuid

from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image, ImageOps

FORMATS_ACCEPTES = {'JPEG', 'PNG', 'WEBP'}

# Image piégée (« bombe de décompression ») : un PNG de 500 Ko peut
# annoncer 13 000 × 13 000 pixels et occuper 1,5 Go une fois décodé.
# Les dimensions sont lues dans l'en-tête, AVANT de décoder l'image :
# au-delà de 40 millions de pixels (une photo de téléphone en fait 12 à
# 50), le fichier est refusé sans être chargé en mémoire.
PIXELS_MAX = 40_000_000
Image.MAX_IMAGE_PIXELS = PIXELS_MAX


def valider_et_optimiser_image(fichier, taille_max_mo, dimension_max):
    """
    1. Refuse les fichiers trop lourds ou qui ne sont pas de vrais JPG/PNG/WebP
       (un WebP est converti en JPG).
    2. Redresse l'image selon son orientation EXIF puis supprime toutes les
       métadonnées (dont la position GPS de l'appareil photo).
    3. Réduit l'image à `dimension_max` pixels de côté et la recompresse :
       une photo de téléphone de 5 Mo descend autour de 200-400 Ko.
    4. Renomme le fichier avec un nom aléatoire (le nom d'origine peut
       contenir des informations personnelles).
    """
    if fichier is None or fichier is False:
        return fichier

    # Fichier déjà enregistré (formulaire de profil sans nouvelle photo)
    if not hasattr(fichier, 'content_type'):
        return fichier

    if fichier.size > taille_max_mo * 1024 * 1024:
        raise ValidationError(
            f"Image trop lourde ({fichier.size / 1024 / 1024:.1f} Mo). "
            f"Taille maximale : {taille_max_mo} Mo."
        )

    trop_grande = (
        "Image trop grande ({}). "
        "Envoyez une photo prise avec un téléphone ou un appareil photo."
    )
    try:
        fichier.seek(0)
        image = Image.open(fichier)
        format_origine = image.format
        largeur, hauteur = image.size
    except Image.DecompressionBombError:
        # Pillow refuse lui-même au-delà de 2 × PIXELS_MAX
        raise ValidationError(trop_grande.format("plus de 80 millions de pixels"))
    except Exception:
        raise ValidationError("Ce fichier n'est pas une image valide.")

    if largeur * hauteur > PIXELS_MAX:
        raise ValidationError(trop_grande.format(f"{largeur} × {hauteur} pixels"))

    try:
        image.load()
    except Exception:
        raise ValidationError("Ce fichier n'est pas une image valide.")

    if format_origine not in FORMATS_ACCEPTES:
        raise ValidationError("Formats acceptés : JPG, PNG ou WebP.")

    garder_png = format_origine == 'PNG' and image.mode in ('RGBA', 'LA', 'P')
    contenu = reduire_image(image, 'PNG' if garder_png else 'JPEG', dimension_max)
    extension, type_mime = ('png', 'image/png') if garder_png else ('jpg', 'image/jpeg')

    return SimpleUploadedFile(
        f'{uuid.uuid4().hex}.{extension}', contenu, content_type=type_mime
    )


def reduire_image(image, format_sortie, dimension_max):
    """
    Redresse l'image (orientation EXIF), la réduit à `dimension_max` pixels
    de côté et la réenregistre SANS métadonnées. Renvoie les octets.
    Utilisé à l'envoi d'une photo et par la commande `nettoyer_donnees`.
    """
    image = ImageOps.exif_transpose(image)
    image.thumbnail((dimension_max, dimension_max))

    sortie = io.BytesIO()
    if format_sortie == 'PNG':
        image.save(sortie, format='PNG', optimize=True)
    else:
        image.convert('RGB').save(sortie, format='JPEG', quality=82, optimize=True)
    return sortie.getvalue()
