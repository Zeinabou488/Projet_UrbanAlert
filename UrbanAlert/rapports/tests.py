# ==========================================
# TESTS : MODULE RAPPORTS
# Tests de non-régression des correctifs de sécurité
# Lancer : python manage.py test rapports
# ==========================================

import uuid

from django.conf import settings
from django.core.files.base import ContentFile
from django.test import TestCase

from utilisateurs.models import Utilisateur
from .models import RapportPDF


class RapportsPrivesTests(TestCase):
    """Les rapports PDF ne doivent être accessibles qu'aux administrateurs."""

    def setUp(self):
        self.admin = Utilisateur.objects.create_superuser(
            'admin_test', 'admin@exemple.test', 'MotDePasse-Test-123'
        )
        self.citoyen = Utilisateur.objects.create_user(
            'citoyen_test', 'citoyen@exemple.test', 'MotDePasse-Test-123'
        )
        self.rapport = RapportPDF(
            type_rapport='hebdomadaire',
            periode_debut='2026-01-01',
            periode_fin='2026-01-07',
            genere_par=self.admin,
        )
        self.rapport.fichier_pdf.save(
            f'test_{uuid.uuid4().hex}.pdf', ContentFile(b'%PDF-1.4 test')
        )

    def tearDown(self):
        # Ne pas laisser de fichier de test dans prive/rapports/
        self.rapport.fichier_pdf.delete(save=False)

    def test_fichier_stocke_hors_de_media(self):
        chemin = self.rapport.fichier_pdf.path
        self.assertTrue(chemin.startswith(str(settings.PRIVATE_MEDIA_ROOT)))
        self.assertFalse(chemin.startswith(str(settings.MEDIA_ROOT)))

    def test_telechargement_refuse_aux_anonymes_et_citoyens(self):
        url = f'/admin/rapports/{self.rapport.pk}/telecharger/'

        self.assertEqual(self.client.get(url).status_code, 302)

        self.client.force_login(self.citoyen)
        self.assertEqual(self.client.get(url).status_code, 302)

    def test_telechargement_autorise_a_l_admin(self):
        self.client.force_login(self.admin)
        reponse = self.client.get(f'/admin/rapports/{self.rapport.pk}/telecharger/')
        self.assertEqual(reponse.status_code, 200)
        self.assertEqual(reponse['Content-Type'], 'application/pdf')
        self.assertEqual(b''.join(reponse.streaming_content), b'%PDF-1.4 test')
