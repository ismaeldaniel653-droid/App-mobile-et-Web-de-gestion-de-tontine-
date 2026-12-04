import { Link, Route, Routes } from "react-router-dom";
import EcranConnexion from "./pages/EcranConnexion.jsx";
import DetailTontine from "./pages/DetailTontine.jsx";
import CreationTontine from "./pages/CreationTontine.jsx";
import MesTontines from "./pages/MesTontines.jsx";
import PageRejoindre from "./pages/PageRejoindre.jsx";
import PageVerifierRecu from "./pages/PageVerifierRecu.jsx";

const fonctionnalites = [
  ["🧾", "Reçus vérifiables", "Des reçus horodatés pour retrouver facilement les paiements enregistrés."],
  ["👥", "Membres et cotisations", "Les rôles, les mains et les cotisations de votre groupe au même endroit."],
  ["🛡️", "Suivi transparent", "Un historique clair des écritures et des décisions de votre tontine."],
];

function Logo() {
  return (
    <Link to="/" className="flex items-center gap-2.5 text-xl font-black tracking-tight text-texte">
      <span className="grid h-9 w-9 place-items-center rounded-xl border border-bordure-claire bg-surface-clair text-accent">
        V
      </span>
      vakoa<span className="-ml-2 text-accent">.</span>
    </Link>
  );
}

function Accueil() {
  return (
    <main className="min-h-screen overflow-hidden bg-noir text-texte">
      <div className="mx-auto w-full max-w-6xl px-6">
        <header className="flex items-center justify-between border-b border-bordure py-5">
          <Logo />
          <nav className="hidden items-center gap-8 text-sm text-texte-doux md:flex">
            <a href="#fonctionnalites" className="transition hover:text-texte">Fonctionnalités</a>
            <a href="#confiance" className="transition hover:text-texte">Confiance</a>
            <a href="#offres" className="transition hover:text-texte">Offres</a>
          </nav>
          <Link
            to="/connexion"
            className="rounded-xl bg-gradient-to-br from-accent-clair to-accent px-5 py-3 text-sm font-extrabold text-noir transition hover:brightness-110"
          >
            Se connecter
          </Link>
        </header>

        <section className="grid items-center gap-14 py-16 md:grid-cols-[1.05fr_0.95fr] md:py-24">
          <div>
            <span className="inline-flex rounded-full border border-accent/40 bg-accent/10 px-4 py-2 text-xs font-semibold text-accent">
              La confiance au cœur de votre tontine
            </span>
            <h1 className="mt-6 max-w-2xl text-4xl font-black leading-[1.08] tracking-tight text-texte md:text-6xl">
              L’infrastructure de confiance des <span className="text-accent">tontines.</span>
            </h1>
            <p className="mt-6 max-w-xl text-base leading-7 text-texte-doux md:text-lg">
              Organisez les cotisations, suivez les tours et gardez une trace claire des
              paiements de votre groupe. Les fonds restent chez vous : Vakoa ne les détient
              ni ne les transfère.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link
                to="/connexion"
                className="rounded-xl bg-gradient-to-br from-accent-clair to-accent px-6 py-3.5 text-sm font-extrabold text-noir transition hover:brightness-110"
              >
                Créer ma tontine gratuitement
              </Link>
              <a
                href="#fonctionnalites"
                className="rounded-xl border border-bordure-claire px-6 py-3.5 text-sm font-semibold text-texte transition hover:border-accent/50"
              >
                Découvrir Vakoa
              </a>
            </div>
            <div className="mt-8 flex flex-wrap gap-x-8 gap-y-3 text-sm text-texte-doux">
              <span><b className="text-texte">10 membres</b> en offre gratuite</span>
              <span><b className="text-texte">0 FCFA</b> détenu par la plateforme</span>
            </div>
          </div>

          <div className="relative py-5">
            <div className="absolute -right-2 top-0 z-10 rounded-2xl border border-bordure bg-surface px-4 py-3 text-xs shadow-doux md:-right-5">
              <b className="text-succes">✓ Paiement enregistré</b>
              <p className="mt-1 text-texte-doux">Reçu horodaté · 20 000 FCFA</p>
            </div>
            <div className="rounded-3xl border border-accent/30 bg-gradient-to-br from-[#1a1608] via-surface to-noir-clair p-6 shadow-doux md:p-8">
              <p className="text-xs text-texte-doux">Njangi des Cadres — Douala · Cycle 3</p>
              <h2 className="mt-3 text-3xl font-black tracking-tight">255 000 <span className="text-sm font-medium text-texte-doux">/ 300 000 FCFA</span></h2>
              <div className="mt-4 h-2 overflow-hidden rounded-full bg-surface-clair">
                <div className="h-full w-[85%] rounded-full bg-gradient-to-r from-accent to-accent-clair" />
              </div>
              <p className="mt-3 text-xs leading-5 text-texte-doux">
                11 cotisations reçues sur 15 membres · prochain bénéficiaire : Awa M.
              </p>
              <div className="mt-6 space-y-2.5">
                <div className="flex items-center justify-between rounded-xl border border-bordure bg-noir-clair px-4 py-3 text-xs">
                  <span>Jean-Claude T.</span><b className="text-succes">Payé · 20 000 F</b>
                </div>
                <div className="flex items-center justify-between rounded-xl border border-bordure bg-noir-clair px-4 py-3 text-xs">
                  <span>Flore E.</span><b className="text-danger">En retard</b>
                </div>
                <div className="flex items-center justify-between rounded-xl border border-bordure bg-noir-clair px-4 py-3 text-xs">
                  <b className="text-accent">Tour 8/15</b><span className="text-texte-doux">Suivi du cycle</span>
                </div>
              </div>
            </div>
            <div className="absolute -bottom-2 -left-2 rounded-2xl border border-bordure bg-surface px-4 py-3 text-xs shadow-doux md:-left-5">
              <b className="text-accent">Caisse de réserve</b>
              <p className="mt-1 text-texte-doux">45 000 / 100 000 FCFA</p>
            </div>
          </div>
        </section>

        <section id="fonctionnalites" className="border-t border-bordure py-16 md:py-20">
          <div className="max-w-2xl">
            <p className="mb-3 text-xs font-bold uppercase tracking-[0.22em] text-accent">Fonctionnalités</p>
            <h2 className="text-3xl font-extrabold tracking-tight md:text-4xl">
              Plus qu’un carnet numérique : un suivi clair pour tous.
            </h2>
          </div>
          <div className="mt-9 grid gap-4 md:grid-cols-3">
            {fonctionnalites.map(([icone, titre, description]) => (
              <article key={titre} className="rounded-2xl border border-bordure bg-surface p-6">
                <span className="mb-5 grid h-12 w-12 place-items-center rounded-xl border border-accent/30 bg-accent/10 text-xl">
                  {icone}
                </span>
                <h3 className="text-base font-bold">{titre}</h3>
                <p className="mt-2 text-sm leading-6 text-texte-doux">{description}</p>
              </article>
            ))}
          </div>
        </section>

        <section id="confiance" className="mb-16 rounded-3xl border border-accent/30 bg-gradient-to-br from-[#1a1608] to-surface p-8 md:mb-20 md:flex md:items-center md:justify-between md:gap-10 md:p-12">
          <div>
            <p className="mb-3 text-xs font-bold uppercase tracking-[0.22em] text-accent">Confiance & transparence</p>
            <h2 className="max-w-2xl text-2xl font-extrabold leading-tight md:text-3xl">
              Vos fonds restent chez vous. Vos écritures restent traçables.
            </h2>
            <p className="mt-4 max-w-2xl text-sm leading-6 text-texte-doux">
              En phase 1, Vakoa organise et trace les paiements encaissés hors plateforme.
              Aucun transfert d’argent n’est effectué par l’application.
            </p>
          </div>
          <Link
            id="offres"
            to="/connexion"
            className="mt-7 inline-flex shrink-0 rounded-xl bg-gradient-to-br from-accent-clair to-accent px-6 py-3.5 text-sm font-extrabold text-noir transition hover:brightness-110 md:mt-0"
          >
            Commencer gratuitement
          </Link>
        </section>
      </div>
      <footer className="border-t border-bordure bg-noir-clair py-7 text-center text-xs text-texte-faible">
        © 2026 Vakoa — Dschang, Cameroun
      </footer>
    </main>
  );
}

function Connexion() {
  return (
    <main className="grid min-h-screen place-items-center bg-noir px-6 py-12 text-texte">
      <section className="w-full max-w-md rounded-3xl border border-bordure bg-surface p-8 shadow-doux md:p-10">
        <Logo />
        <h1 className="mt-8 text-3xl font-bold">Connexion sécurisée</h1>
        <p className="mt-3 leading-7 text-texte-doux">Saisissez votre numéro pour recevoir un code à usage unique.</p>
        <EcranConnexion />
      </section>
    </main>
  );
}

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Accueil />} />
      <Route path="/connexion" element={<Connexion />} />
      <Route path="/rejoindre/:jeton" element={<PageRejoindre />} />
      <Route path="/tableau-de-bord" element={<MesTontines />} />
      <Route path="/tontines/nouvelle" element={<CreationTontine />} />
      <Route path="/tontines/:id" element={<DetailTontine />} />
      <Route path="/verifier-recu" element={<PageVerifierRecu />} />
      <Route path="*" element={<Accueil />} />
    </Routes>
  );
}
