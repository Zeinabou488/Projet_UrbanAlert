// Tests des blocs du lot 4 bis (dégâts causés par un tiers).
// Règles visées : la plaque n'apparaît que si le serveur l'a envoyée
// (auteur ou service), une conduite dangereuse n'a pas de « réparation
// payée », et seul l'administrateur voit le bouton « Masquer » d'une
// réponse du service.

import { TestBed } from '@angular/core/testing';

import { CauseDegat, ReponseService } from '../core/modeles';
import { BlocCause, ReponsesDuService } from './degats';

const CAUSE: CauseDegat = {
  vehicule: 'camion',
  vehicule_libelle: 'Camion (benne, toupie, remorque)',
  responsable_identifie: true,
  vehicule_immobilise: false,
  reparation_payee: false,
  prive: null,
  suivi: null,
};

function cause(valeurs: Partial<CauseDegat> = {}, conduite = false) {
  TestBed.configureTestingModule({ imports: [BlocCause] });
  const fixture = TestBed.createComponent(BlocCause);
  fixture.componentRef.setInput('cause', { ...CAUSE, ...valeurs });
  fixture.componentRef.setInput('conduite', conduite);
  fixture.detectChanges();
  return (fixture.nativeElement as HTMLElement).textContent ?? '';
}

describe('BlocCause', () => {
  it('montre au public le véhicule et la suite donnée, sans plaque', () => {
    const texte = cause();
    expect(texte).toContain('Camion (benne, toupie, remorque)');
    expect(texte).toContain('Responsable identifié');
    expect(texte).toContain('pas encore');
    expect(texte).not.toContain('Plaque');
  });

  it("montre la plaque et le récit quand le serveur les envoie (auteur ou service)", () => {
    const texte = cause({ prive: { plaque: 'RC 1234 AB', date_faits: null, recit: 'Monté sur le trottoir.' } });
    expect(texte).toContain('RC 1234 AB');
    expect(texte).toContain('Monté sur le trottoir.');
    expect(texte).toContain('Visible de vous et du service seulement');
  });

  it("n'annonce pas de réparation pour une conduite dangereuse", () => {
    const texte = cause({ responsable_identifie: false }, true);
    expect(texte).toContain('Véhicule signalé');
    expect(texte).not.toContain('Réparation');
  });
});

describe('ReponsesDuService', () => {
  const REPONSE: ReponseService = {
    id: 1, texte: 'Le camion a été identifié.', date: '2026-12-22T10:00:00+00:00',
    service: 'Service de la voirie', auteur: null, masquee: false, motif_masquage: '',
  };

  function monter(peutMasquer: boolean) {
    TestBed.configureTestingModule({ imports: [ReponsesDuService] });
    const fixture = TestBed.createComponent(ReponsesDuService);
    fixture.componentRef.setInput('reponses', [REPONSE]);
    fixture.componentRef.setInput('peutMasquer', peutMasquer);
    fixture.detectChanges();
    return { fixture, element: fixture.nativeElement as HTMLElement };
  }

  it('affiche la réponse officielle au nom du service, sans bouton pour le public', () => {
    const { element } = monter(false);
    expect(element.textContent).toContain('Service de la voirie');
    expect(element.textContent).toContain('Réponse officielle');
    expect(element.querySelector('button')).toBeNull();
  });

  it("laisse l'administrateur masquer une réponse", () => {
    const { fixture, element } = monter(true);
    const masquees: ReponseService[] = [];
    fixture.componentInstance.masquer.subscribe((r) => masquees.push(r));
    element.querySelector('button')!.click();
    expect(masquees).toEqual([REPONSE]);
  });
});
