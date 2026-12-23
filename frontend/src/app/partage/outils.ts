// ==========================================
// PETITS OUTILS : dates relatives, pluriels, avatar
// ==========================================

import { ChangeDetectionStrategy, Component, Pipe, PipeTransform, input } from '@angular/core';

const RTF = new Intl.RelativeTimeFormat('fr', { numeric: 'auto' });
const DATE_LONGUE = new Intl.DateTimeFormat('fr-FR', { day: 'numeric', month: 'long', year: 'numeric' });
const DATE_HEURE = new Intl.DateTimeFormat('fr-FR', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' });
// Lot 9 : versions courtes pour les lignes compactes (« il y a 4 j », « 18 sept. »)
const RTF_COURT = new Intl.RelativeTimeFormat('fr', { numeric: 'auto', style: 'short' });
const DATE_COURTE = new Intl.DateTimeFormat('fr-FR', { day: 'numeric', month: 'short' });
const DATE_COURTE_ANNEE = new Intl.DateTimeFormat('fr-FR', { day: 'numeric', month: 'short', year: 'numeric' });

/**
 * « il y a 3 heures », « hier », « le 12 juin 2026 » au-delà d'un mois.
 * En court : « il y a 3 h », « hier », « 12 juin » (l'année si ce n'est pas celle en cours).
 */
export function tempsRelatif(iso: string | null | undefined, court = false): string {
  if (!iso) return '';
  const date = new Date(iso);
  const secondes = Math.round((date.getTime() - Date.now()) / 1000);
  const abs = Math.abs(secondes);
  const rtf = court ? RTF_COURT : RTF;
  if (abs < 60) return "à l'instant";
  if (abs < 3600) return rtf.format(Math.round(secondes / 60), 'minute');
  if (abs < 86400) return rtf.format(Math.round(secondes / 3600), 'hour');
  if (abs < 86400 * 30) return rtf.format(Math.round(secondes / 86400), 'day');
  if (court) return (date.getFullYear() === new Date().getFullYear() ? DATE_COURTE : DATE_COURTE_ANNEE).format(date);
  return `le ${DATE_LONGUE.format(date)}`;
}

@Pipe({ name: 'relatif' })
export class TempsRelatifPipe implements PipeTransform {
  transform(iso: string | null | undefined, court = false): string {
    return tempsRelatif(iso, court);
  }
}

@Pipe({ name: 'dateLongue' })
export class DateLonguePipe implements PipeTransform {
  transform(iso: string | null | undefined, avecHeure = false): string {
    if (!iso) return '';
    return (avecHeure ? DATE_HEURE : DATE_LONGUE).format(new Date(iso));
  }
}

/**
 * Nom d'un service dans une phrase : « transmis au service de la voirie ».
 * Accepte une catégorie (champ service, sinon son nom) ou le nom seul.
 */
@Pipe({ name: 'service' })
export class NomServicePipe implements PipeTransform {
  transform(c: { service?: string; nom: string } | string | null | undefined): string {
    return nomService(c);
  }
}

export function nomService(c: { service?: string; nom: string } | string | null | undefined): string {
  if (!c) return 'service';
  const nom = typeof c === 'string' ? c : c.service || `service ${c.nom}`;
  return /^service\b/i.test(nom) ? `s${nom.slice(1)}` : nom;
}

/** « 1 signalement », « 3 signalements » */
@Pipe({ name: 'pluriel' })
export class PlurielPipe implements PipeTransform {
  transform(n: number | null | undefined, singulier: string, pluriel?: string): string {
    const valeur = n ?? 0;
    const mot = valeur > 1 ? (pluriel ?? `${singulier}s`) : singulier;
    return `${valeur.toLocaleString('fr-FR')} ${mot}`;
  }
}

@Component({
  selector: 'ua-avatar',
  template: `
    @if (photo()) {
      <img [src]="photo()" alt="" [width]="taille()" [height]="taille()" loading="lazy" />
    } @else {
      <span aria-hidden="true">{{ initiales() }}</span>
    }
  `,
  host: { '[style.--taille.px]': 'taille()' },
  styles: `
    :host { display: inline-grid; place-items: center; flex-shrink: 0; width: var(--taille); height: var(--taille);
      border-radius: 50%; overflow: hidden; background: var(--encre-3); color: #fff;
      font-size: calc(var(--taille) * 0.38); font-weight: 800; letter-spacing: 0.02em; }
    img { width: 100%; height: 100%; object-fit: cover; }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class Avatar {
  readonly photo = input<string | null>(null);
  readonly initiales = input<string>('?');
  readonly taille = input(36);
}
