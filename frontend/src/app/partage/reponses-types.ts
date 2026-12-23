// ==========================================
// RÉPONSES TYPES (lot 6 bis)
// Liste déroulante « Réponses types… » au-dessus d'une zone de texte :
// le texte choisi est inséré, avec ses repères remplacés ({numero},
// {type}, {quartier}, {commune}, {service}). Les réponses d'un service
// sont chargées une fois puis gardées en mémoire.
// ==========================================

import { ChangeDetectionStrategy, Component, Injectable, computed, effect, inject, input, output, signal } from '@angular/core';
import { Observable, catchError, of, shareReplay, map } from 'rxjs';

import { Api } from '../core/api';
import { ReponseType, ResumeSignalement, UsageReponse } from '../core/modeles';
import { Icone } from './icone';

/** Remplace les repères d'une réponse type par les informations du signalement. */
export function remplirReponse(texte: string, s: Pick<ResumeSignalement, 'id' | 'sous_categorie' | 'quartier' | 'commune' | 'categorie'>) {
  const valeurs: Record<string, string> = {
    numero: String(s.id),
    type: s.sous_categorie.nom.toLowerCase(),
    quartier: s.quartier.nom,
    commune: s.commune.nom,
    service: (s.categorie.service ?? s.categorie.nom).replace(/^Service /, 'service '),
  };
  return texte.replace(/\{(numero|type|quartier|commune|service)\}/g, (_, cle: string) => valeurs[cle]);
}

@Injectable({ providedIn: 'root' })
export class ReponsesTypesCache {
  private readonly api = inject(Api);
  private readonly parService = new Map<number, Observable<ReponseType[]>>();

  pour(service: number): Observable<ReponseType[]> {
    let liste = this.parService.get(service);
    if (!liste) {
      liste = this.api.reponsesTypes(service).pipe(
        map((r) => r.reponses),
        catchError(() => of([] as ReponseType[])),
        shareReplay(1),
      );
      this.parService.set(service, liste);
    }
    return liste;
  }

  /** Après une modification sur la page « Réponses types ». */
  oublier(service?: number) {
    if (service === undefined) this.parService.clear();
    else this.parService.delete(service);
  }
}

@Component({
  selector: 'ua-choix-reponse',
  imports: [Icone],
  template: `
    @if (liste().length) {
      <label class="choix">
        <ua-icone nom="texte-type" [taille]="16" />
        <span class="lecteur-seul">Insérer une réponse type</span>
        <select class="controle controle-sm" (change)="choisir($event)">
          <option value="">Réponses types…</option>
          @for (r of liste(); track r.id) {
            <option [value]="r.id">{{ r.titre }}</option>
          }
        </select>
      </label>
    }
  `,
  styles: `
    .choix { display: inline-flex; align-items: center; gap: 0.4rem; color: var(--texte-2); max-width: 100%; }
    select { min-width: 0; max-width: 100%; }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class ChoixReponse {
  readonly usage = input.required<UsageReponse>();
  readonly signalement = input.required<Pick<ResumeSignalement, 'id' | 'sous_categorie' | 'quartier' | 'commune' | 'categorie'>>();
  /** Réponses déjà connues (fiche) ; sinon chargées pour le service du signalement */
  readonly reponses = input<ReponseType[] | null>(null);
  readonly choisi = output<string>();

  private readonly cache = inject(ReponsesTypesCache);
  private readonly chargees = signal<ReponseType[]>([]);

  protected readonly liste = computed(() =>
    (this.reponses() ?? this.chargees()).filter((r) => r.usage === this.usage()),
  );

  constructor() {
    effect((nettoyer) => {
      if (this.reponses()) return;
      const abonnement = this.cache.pour(this.signalement().categorie.id).subscribe((l) => this.chargees.set(l));
      nettoyer(() => abonnement.unsubscribe());
    });
  }

  protected choisir(evenement: Event) {
    const select = evenement.target as HTMLSelectElement;
    const reponse = this.liste().find((r) => String(r.id) === select.value);
    select.value = '';
    if (reponse) this.choisi.emit(remplirReponse(reponse.texte, this.signalement()));
  }
}
