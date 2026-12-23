// ==========================================
// ICÔNES (Lucide, licence ISC)
// Seules les icônes listées ici sont incluses dans le build.
// Usage : <ua-icone nom="map-pin" [taille]="18" />
// ==========================================

import { ChangeDetectionStrategy, Component, ElementRef, Renderer2, effect, inject, input } from '@angular/core';
import {
  Activity, ArrowLeft, ArrowLeftRight, ArrowRight, Award, Ban, Bell, Building2, Calendar, CalendarClock, Camera,
  ChartColumn, Check, CheckCheck, ChevronDown, Copy, Scale, Waves,
  ChevronLeft, ChevronRight, CircleCheck, CircleHelp, CircleX, Clock, Construction, Download, Droplets,
  Eye, EyeOff, FileText, Funnel, Hand, HeartPulse, Hourglass, House, Image, Inbox, Info, KeyRound,
  Landmark, Layers, LayoutDashboard, Leaf, List, LocateFixed, Lock, LogIn, LogOut, Mail, Map, MapPin,
  Megaphone, Menu, MessageCircle, Pencil, Phone, Plus, RefreshCw, RotateCcw, Route, Search, Send,
  Shield, ShieldCheck, Siren, SlidersHorizontal, ThumbsUp, Timer, Trash2, TrendingUp, TriangleAlert,
  Trophy, Undo2, Upload, User, UserPlus, Users, X, Zap, Star, Flame, BadgeCheck, Sunrise, Compass, Gauge,
  Wallet, Banknote, PiggyBank, Smartphone,
  Truck, Video, HeartHandshake, MessageSquareQuote, FileDown,
  Target, Flag, ScrollText, UserCheck, UserMinus, MapPinCheck, Copy as CopyIcon,
  StickyNote, SquareCheck, FileSpreadsheet, PanelRight, Printer, MessageSquareText, ListChecks, UserRoundX,
  BellRing, BellOff, Link, Share2, Rows2, Rows4,
} from 'lucide';

type NoeudIcone = [string, Record<string, string | number | undefined>][];

const ICONES: Record<string, NoeudIcone> = {
  activite: Activity, 'fleche-gauche': ArrowLeft, 'fleche-droite': ArrowRight, interdit: Ban,
  cloche: Bell, transfert: ArrowLeftRight, echeance: CalendarClock, 'double-coche': CheckCheck,
  doublon: Copy, balance: Scale, vagues: Waves,
  batiment: Building2, calendrier: Calendar, photo: Camera, graphique: ChartColumn, coche: Check,
  'chevron-bas': ChevronDown, 'chevron-gauche': ChevronLeft, 'chevron-droite': ChevronRight,
  'cercle-coche': CircleCheck, aide: CircleHelp, 'cercle-croix': CircleX, horloge: Clock,
  chantier: Construction, telecharger: Download, gouttes: Droplets, oeil: Eye, 'oeil-barre': EyeOff,
  document: FileText, filtre: Funnel, main: Hand, sante: HeartPulse, sablier: Hourglass, maison: House,
  image: Image, boite: Inbox, info: Info, cle: KeyRound, institution: Landmark, calques: Layers,
  tableau: LayoutDashboard, feuille: Leaf, liste: List, localiser: LocateFixed, cadenas: Lock,
  connexion: LogIn, deconnexion: LogOut, mail: Mail, carte: Map, repere: MapPin, megaphone: Megaphone,
  menu: Menu, bulle: MessageCircle, crayon: Pencil, telephone: Phone, plus: Plus, actualiser: RefreshCw,
  rouvrir: RotateCcw, route: Route, chercher: Search, envoyer: Send, bouclier: Shield,
  'bouclier-ok': ShieldCheck, sirene: Siren, reglages: SlidersHorizontal, pouce: ThumbsUp, chrono: Timer,
  poubelle: Trash2, tendance: TrendingUp, alerte: TriangleAlert, annuler: Undo2, envoi: Upload,
  utilisateur: User, inscription: UserPlus, utilisateurs: Users, croix: X, eclair: Zap,
  medaille: Award, trophee: Trophy, etoile: Star, flamme: Flame, verifie: BadgeCheck, aube: Sunrise,
  boussole: Compass, jauge: Gauge,
  portefeuille: Wallet, billet: Banknote, cagnotte: PiggyBank, mobile: Smartphone,
  camion: Truck, video: Video, merci: HeartHandshake, reponse: MessageSquareQuote, dossier: FileDown,
  cible: Target, drapeau: Flag, charte: ScrollText,
  // Lot 6 : prise en charge, dossier rendu, équipe sur place, copier
  prendre: UserCheck, liberer: UserMinus, 'sur-place': MapPinCheck, copier: CopyIcon,
  // Lot 6 bis : notes, sélection, export, aperçu, impression, réponses types, tournée, refus
  note: StickyNote, 'case-cochee': SquareCheck, tableur: FileSpreadsheet, apercu: PanelRight, imprimer: Printer,
  'texte-type': MessageSquareText, tournee: ListChecks, refuser: UserRoundX,
  // Lot 7 : suivre, alertes de quartier, partage
  'cloche-active': BellRing, 'cloche-barree': BellOff, lien: Link, partager: Share2,
  // Lot 9 : densité de la file
  confort: Rows2, compact: Rows4,
};

/** Icône Font Awesome enregistrée en base (catégories) → icône Lucide. */
const ICONES_CATEGORIES: Record<string, string> = {
  'fa-road': 'route',
  'fa-tint': 'gouttes',
  'fa-bolt': 'eclair',
  'fa-trash': 'poubelle',
  'fa-building': 'batiment',
  'fa-leaf': 'feuille',
  'fa-heartbeat': 'sante',
  'fa-shield-alt': 'bouclier',
  'fa-landmark': 'institution',
};

/** Icône d'une catégorie : nom Lucide (« route ») ou ancien nom Font Awesome. */
export function iconeCategorie(icone: string | undefined): string {
  if (icone && icone in ICONES) return icone;
  return ICONES_CATEGORIES[icone ?? ''] ?? 'alerte';
}

const SVG = 'http://www.w3.org/2000/svg';

@Component({
  selector: 'ua-icone',
  template: '',
  changeDetection: ChangeDetectionStrategy.OnPush,
  host: { 'aria-hidden': 'true', class: 'icone' },
  styles: `
    :host { display: inline-flex; line-height: 0; }
    :host ::ng-deep svg { display: block; }
  `,
})
export class Icone {
  readonly nom = input.required<string>();
  readonly taille = input<number>(20);
  readonly epaisseur = input<number>(2);

  private readonly hote = inject(ElementRef<HTMLElement>);
  private readonly r = inject(Renderer2);

  constructor() {
    effect(() => {
      const noeuds = ICONES[this.nom()] ?? ICONES['aide'];
      const taille = String(this.taille());
      const svg = this.r.createElement('svg', SVG) as SVGElement;
      const attributs: Record<string, string> = {
        xmlns: SVG, width: taille, height: taille, viewBox: '0 0 24 24', fill: 'none',
        stroke: 'currentColor', 'stroke-width': String(this.epaisseur()),
        'stroke-linecap': 'round', 'stroke-linejoin': 'round', focusable: 'false',
      };
      for (const [cle, valeur] of Object.entries(attributs)) this.r.setAttribute(svg, cle, valeur);
      for (const [balise, attrs] of noeuds) {
        const el = this.r.createElement(balise, SVG);
        for (const [cle, valeur] of Object.entries(attrs)) {
          if (valeur !== undefined) this.r.setAttribute(el, cle, String(valeur));
        }
        this.r.appendChild(svg, el);
      }
      const hote = this.hote.nativeElement as HTMLElement;
      hote.replaceChildren(svg);
    });
  }
}
