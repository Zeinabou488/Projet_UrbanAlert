# Interface d'UrbanAlert (Angular 22)

Prérequis : Node.js 22.22+ ou 24.15+.

```bash
npm install                  # dépendances
npm run build                # construit l'interface dans ../UrbanAlert/spa/ (servie par Django)
npm start                    # développement sur http://localhost:4200 (Django doit tourner sur le port 8000)
DJANGO_PORT=8001 npm start   # si Django tourne sur un autre port
npx ng test --watch=false    # tests
```

Documentation complète (organisation, design, pages, bugs corrigés) :
[../journal_des_modifications/frontend-angular.md](../journal_des_modifications/frontend-angular.md).
