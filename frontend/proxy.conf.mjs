// Serveur de développement Angular (npm start, http://localhost:4200) :
// les appels /api/, les photos /media/ et l'administration Django sont
// transmis à Django. Si ADMIN_URL est changé dans le .env, le donner aussi ici :
//   DJANGO_ADMIN=mon-adresse npm start
// Django tourne sur le port 8000 par défaut ; pour un autre port :
//   DJANGO_PORT=8001 npm start
const django = `http://127.0.0.1:${process.env.DJANGO_PORT || 8000}`;
const admin = `/${(process.env.DJANGO_ADMIN || 'console-django').replace(/^\/+|\/+$/g, '')}`;

export default {
  '/api': { target: django, secure: false },
  '/media': { target: django, secure: false },
  [admin]: { target: django, secure: false },
  '/static': { target: django, secure: false },
};
