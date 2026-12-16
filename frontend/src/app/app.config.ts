import { ViewportScroller, registerLocaleData } from '@angular/common';
import { provideHttpClient, withXsrfConfiguration } from '@angular/common/http';
import localeFr from '@angular/common/locales/fr';
import {
  ApplicationConfig,
  LOCALE_ID,
  inject,
  provideAppInitializer,
  provideBrowserGlobalErrorListeners,
} from '@angular/core';
import { TitleStrategy, provideRouter, withComponentInputBinding, withInMemoryScrolling, withViewTransitions } from '@angular/router';

import { routes } from './app.routes';
import { ReferentielStore } from './core/referentiel';
import { Session } from './core/session';
import { TitreUrbanAlert } from './core/titre';

registerLocaleData(localeFr);

export const appConfig: ApplicationConfig = {
  providers: [
    provideBrowserGlobalErrorListeners(),
    provideRouter(
      routes,
      withComponentInputBinding(),
      withViewTransitions({ skipInitialTransition: true }),
      withInMemoryScrolling({ scrollPositionRestoration: 'enabled', anchorScrolling: 'enabled' }),
    ),
    // Django dépose le cookie « csrftoken » ; Angular le renvoie dans
    // l'en-tête X-CSRFToken de chaque POST/DELETE vers /api/
    provideHttpClient(withXsrfConfiguration({ cookieName: 'csrftoken', headerName: 'X-CSRFToken' })),
    { provide: LOCALE_ID, useValue: 'fr' },
    { provide: TitleStrategy, useClass: TitreUrbanAlert },
    // Les ancres (/profil#points) s'arrêtent sous l'en-tête collant
    provideAppInitializer(() => {
      inject(ViewportScroller).setOffset(() => {
        const entete = parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--entete'));
        return [0, (entete || 64) + 16];
      });
    }),
    // Session et référentiel connus avant le premier affichage
    provideAppInitializer(() => {
      const session = inject(Session);
      const referentiel = inject(ReferentielStore);
      return Promise.all([session.charger(), referentiel.charger().catch(() => null)]).then(() => undefined);
    }),
  ],
};
