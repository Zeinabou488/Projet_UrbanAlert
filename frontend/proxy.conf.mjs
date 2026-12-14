// Serveur de développement Angular (npm start, http://localhost:4200) :
// les appels /api/ et les photos /media/ sont transmis à Django.
// Django tourne sur le port 8000 par défaut ; pour un autre port :
//   DJANGO_PORT=8001 npm start
const django = `http://127.0.0.1:${process.env.DJANGO_PORT || 8000}`;

export default {
  '/api': { target: django, secure: false },
  '/media': { target: django, secure: false },
  '/admin': { target: django, secure: false },
  '/static': { target: django, secure: false },
};
