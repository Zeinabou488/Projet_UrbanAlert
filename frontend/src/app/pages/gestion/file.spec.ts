// Tests du confort de la file (lot 6 bis).
// Règles visées : repères des réponses types remplacés, distances de la
// tournée lisibles, l'agent accepte ou refuse (motif facultatif) ce qu'on
// lui propose, l'administrateur confie sans pouvoir « prendre » lui-même,
// l'auteur d'une note la corrige, l'administrateur la supprime seulement
// (la personne qui l'a écrite est prévenue).

import { signal } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { of } from 'rxjs';

import { Api } from '../../core/api';
import { DetailGestion, MembreService, NoteInterne, SignalementGestion } from '../../core/modeles';
import { Notifications } from '../../core/notifications';
import { Session } from '../../core/session';
import { remplirReponse } from '../../partage/reponses-types';
import { BarreSelection } from './barre-selection';
import { NotesDossier } from './notes';
import { PropositionDossier } from './proposition';
import { distanceLisible } from './tournee';

const VOIRIE = { id: 1, nom: 'Routes et voirie', couleur: '#d2401e', icone: 'fa-road', service: 'Service de la voirie' };

function membre(id: number, nom: string, admin = false): MembreService {
  return { id, nom, username: nom.toLowerCase(), initiales: nom.slice(0, 2).toUpperCase(), photo: null, est_admin_service: admin };
}

function dossier(id: number, autres: Partial<SignalementGestion> = {}): SignalementGestion {
  return {
    id, titre: `Nid-de-poule ${id}`, extrait: '', statut: { code: 'en_attente', libelle: 'En attente' },
    priorite: { code: 'moyen', libelle: 'Moyenne' }, urgence: false, categorie: VOIRIE,
    sous_categorie: { id: 3, nom: 'Nid-de-poule', sensible: false, sans_reparation: false },
    commune: { id: 1, nom: 'Ratoma' }, quartier: { id: 2, nom: 'Kipé' }, adresse: '', position: null,
    nb_votes: 0, nb_commentaires: 0, photo: null, resolu_avec_photo: false, anonyme: false, auteur: null,
    echeance: null, en_retard: false, date_creation: '2026-12-20T10:00:00+00:00', date_modification: '2026-12-20T10:00:00+00:00',
    date_resolution: null, conteste: false, confirme: false, peut_agir: false, prise_en_charge: null, auteur_verifie: false,
    proposition: null, refus: null, pour_moi: false, nb_notes: 0,
    ...autres,
  } as SignalementGestion;
}

function sessionDe(id: number, role: { agent?: boolean; responsable?: boolean }) {
  return {
    utilisateur: signal({ id }), agent: signal(!!role.agent), responsable: signal(!!role.responsable),
    adminService: signal(!!role.responsable), membreService: signal(true), administrateur: signal(false),
  };
}

function configurer(api: Record<string, unknown>, session: ReturnType<typeof sessionDe>) {
  HTMLDialogElement.prototype.showModal ??= function (this: HTMLDialogElement) { this.open = true; };
  HTMLDialogElement.prototype.close ??= function (this: HTMLDialogElement) { this.open = false; };
  const notifications = { succes: vi.fn(), erreur: vi.fn(), info: vi.fn() };
  TestBed.configureTestingModule({
    providers: [
      provideRouter([]),
      { provide: Api, useValue: api },
      { provide: Notifications, useValue: notifications },
      { provide: Session, useValue: session },
    ],
  });
  return notifications;
}

function boutons(element: HTMLElement): string[] {
  return [...element.querySelectorAll('button')].map((b) => b.textContent!.trim()).filter(Boolean);
}

describe('Réponses types et tournée', () => {
  it('remplace les repères par les informations du signalement', () => {
    const texte = remplirReponse('N° {numero} : {type} à {quartier} ({commune}), par le {service}. {inconnu}', dossier(42));
    expect(texte).toBe('N° 42 : nid-de-poule à Kipé (Ratoma), par le service de la voirie. {inconnu}');
  });

  it('affiche des distances lisibles', () => {
    expect(distanceLisible(null)).toBe('');
    expect(distanceLisible(847)).toBe('850 m');
    expect(distanceLisible(4230)).toBe('4,2 km');
  });
});

describe('Proposition d’un dossier', () => {
  const proposition = { ...membre(7, 'Agent'), par: 'Chef', le: '2026-12-22T09:00:00+00:00' };

  it("laisse l'agent refuser avec un motif facultatif", async () => {
    const repondreProposition = vi.fn(() => of({ id: 5, message: 'Dossier refusé.' } as DetailGestion));
    configurer({ repondreProposition }, sessionDe(7, { agent: true }));
    const fixture = TestBed.createComponent(PropositionDossier);
    fixture.componentRef.setInput('dossier', { id: 5, proposition, refus: null, peut_repondre: true, peut_proposer: false } as unknown as DetailGestion);
    fixture.detectChanges();
    const el = fixture.nativeElement as HTMLElement;

    expect(el.textContent).toContain('Chef vous propose ce dossier');
    expect(boutons(el)).toEqual(['Accepter', 'Refuser']);

    (el.querySelectorAll('button')[1] as HTMLButtonElement).click();
    fixture.detectChanges();
    await fixture.whenStable();
    const zone = el.querySelector('textarea')!;
    zone.value = 'Je suis en congé';
    zone.dispatchEvent(new Event('input'));
    (el.querySelector('form') as HTMLFormElement).dispatchEvent(new Event('submit'));
    await fixture.whenStable();

    expect(repondreProposition).toHaveBeenCalledWith(5, 'refuser', 'Je suis en congé');
  });

  it('montre aux autres que la réponse est attendue, sans bouton', () => {
    configurer({}, sessionDe(1, { responsable: true }));
    const fixture = TestBed.createComponent(PropositionDossier);
    fixture.componentRef.setInput('dossier', { id: 5, proposition, refus: null, peut_repondre: false, peut_proposer: true } as unknown as DetailGestion);
    fixture.detectChanges();
    const el = fixture.nativeElement as HTMLElement;
    expect(el.textContent).toContain('Proposé à Agent');
    expect(boutons(el)).toEqual([]);
  });
});

describe('Actions groupées', () => {
  it("l'administrateur confie les dossiers cochés, sans « Je m'en occupe »", async () => {
    const actionGroupee = vi.fn(() => of({ reussis: [1, 2], echecs: [], message: '2 dossiers proposés à Agent.' }));
    const notifications = configurer({ actionGroupee, urlExport: () => '/api/export' }, sessionDe(1, { responsable: true }));
    const fixture = TestBed.createComponent(BarreSelection);
    fixture.componentRef.setInput('dossiers', [dossier(1), dossier(2, { refus: { ...membre(8, 'Autre'), le: null, motif: '' } })]);
    fixture.componentRef.setInput('agents', [membre(7, 'Agent'), membre(8, 'Autre')]);
    fixture.detectChanges();
    const el = fixture.nativeElement as HTMLElement;

    expect(boutons(el)).not.toContain('Je m’en occupe');
    expect(boutons(el)).toContain('Remettre dans la file');
    const choix = el.querySelector('select') as HTMLSelectElement;
    choix.value = '7';
    choix.dispatchEvent(new Event('change'));
    await fixture.whenStable();

    expect(actionGroupee).toHaveBeenCalledWith('proposer', [1, 2], { membre: 7 });
    expect(notifications.succes).toHaveBeenCalledWith('2 dossiers proposés à Agent.');
  });

  it("l'agent accepte les dossiers qu'on lui propose et prend les dossiers libres", () => {
    configurer({ actionGroupee: vi.fn(), urlExport: () => '/api/export' }, sessionDe(7, { agent: true }));
    const fixture = TestBed.createComponent(BarreSelection);
    fixture.componentRef.setInput('dossiers', [dossier(1, { pour_moi: true }), dossier(2, { peut_prendre: true })]);
    fixture.detectChanges();
    const el = fixture.nativeElement as HTMLElement;
    expect(boutons(el)).toEqual(expect.arrayContaining(['Je m’en occupe', 'Accepter', 'Refuser', 'Feuille de tournée']));
    expect(el.querySelector('select')).toBeNull();
  });
});

describe('Notes de l’équipe', () => {
  function note(id: number, auteur: MembreService, droits: Partial<NoteInterne>): NoteInterne {
    return { id, auteur, texte: 'Il faut une échelle', date: '2026-12-22T08:00:00+00:00', modifiee_le: null, peut_modifier: false, peut_supprimer: false, ...droits };
  }

  it("l'administrateur supprime la note d'un agent, qui est prévenu, sans pouvoir la corriger", async () => {
    const supprimerNote = vi.fn(() => of({ notes: [] }));
    const notifications = configurer({ supprimerNote }, sessionDe(1, { responsable: true }));
    const fixture = TestBed.createComponent(NotesDossier);
    fixture.componentRef.setInput('signalement', 5);
    fixture.componentRef.setInput('notes', [note(3, membre(7, 'Agent'), { peut_supprimer: true })]);
    const change = vi.fn();
    fixture.componentInstance.change.subscribe(change);
    fixture.detectChanges();
    const el = fixture.nativeElement as HTMLElement;

    expect(boutons(el)).not.toContain('Corriger');
    [...el.querySelectorAll('button')].find((b) => b.textContent!.includes('Supprimer'))!.click();
    fixture.detectChanges();
    expect(el.textContent).toContain('Agent recevra une notification');
    [...el.querySelectorAll('.confirmation button')].find((b) => b.textContent!.includes('Supprimer'))!.dispatchEvent(new Event('click'));
    await fixture.whenStable();

    expect(supprimerNote).toHaveBeenCalledWith(3);
    expect(change).toHaveBeenCalledWith([]);
    expect(notifications.succes).toHaveBeenCalledWith('Note supprimée : Agent reçoit une notification.');
  });

  it("l'auteur corrige sa propre note", () => {
    configurer({}, sessionDe(7, { agent: true }));
    const fixture = TestBed.createComponent(NotesDossier);
    fixture.componentRef.setInput('signalement', 5);
    fixture.componentRef.setInput('notes', [note(3, membre(7, 'Agent'), { peut_modifier: true, peut_supprimer: true })]);
    fixture.detectChanges();
    const el = fixture.nativeElement as HTMLElement;
    expect(el.textContent).toContain('Vous');
    expect(boutons(el)).toEqual(expect.arrayContaining(['Corriger', 'Supprimer', 'Ajouter']));
  });
});
