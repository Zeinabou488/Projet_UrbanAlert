# Bibliothèques front-end hébergées localement

Ces fichiers étaient auparavant chargés depuis des CDN externes. Ils sont
hébergés ici pour :
- alléger et accélérer le chargement (connexions mobiles à Conakry) ;
- permettre une Content-Security-Policy stricte (`script-src 'self'`) ;
- ne plus dépendre de serveurs tiers.

| Bibliothèque | Version | Source d'origine |
|---|---|---|
| Bootstrap (CSS + JS bundle) | 5.3.0 | cdn.jsdelivr.net/npm/bootstrap@5.3.0 |
| Font Awesome Free (CSS + polices woff2) | 6.4.0 | cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0 |
| Leaflet (CSS, JS, images) | 1.9.4 | unpkg.com/leaflet@1.9.4 |
| Chart.js (UMD) | 4.4.0 | cdn.jsdelivr.net/npm/chart.js@4.4.0 |
| Police Inter variable (latin) | 5.1.0 | cdn.jsdelivr.net/npm/@fontsource-variable/inter@5.1.0 |

Modifications apportées aux fichiers d'origine :
- suppression des commentaires `sourceMappingURL` (fichiers .map non fournis) ;
- Font Awesome : suppression des références aux polices `.ttf` (seules les
  `.woff2`, supportées par tous les navigateurs récents, sont gardées).

Pour mettre à jour une bibliothèque : remplacer le fichier par la nouvelle
version et refaire les deux modifications ci-dessus.
