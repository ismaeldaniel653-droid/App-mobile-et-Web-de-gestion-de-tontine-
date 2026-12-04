import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { clientApi } from "../api/clientApi.js";

function messageErreur(erreur) {
  const donnees = erreur.response?.data;
  if (typeof donnees?.detail === "string") {
    return donnees.detail;
  }
  if (donnees && typeof donnees === "object") {
    const premierChamp = Object.entries(donnees)[0];
    if (premierChamp) {
      const valeur = Array.isArray(premierChamp[1]) ? premierChamp[1][0] : premierChamp[1];
      return `${premierChamp[0]} : ${valeur}`;
    }
  }
  return "Impossible de créer la tontine. Vérifiez les informations et réessayez.";
}

export default function CreationTontine() {
  const naviguer = useNavigate();
  const [nom, setNom] = useState("");
  const [montant, setMontant] = useState("");
  const [frequence, setFrequence] = useState("hebdomadaire");
  const [nombreMains, setNombreMains] = useState("10");
  const [dateDebut, setDateDebut] = useState(() => new Date().toISOString().slice(0, 10));
  const [pourcentageReserve, setPourcentageReserve] = useState("0");
  const [chargement, setChargement] = useState(false);
  const [erreur, setErreur] = useState("");

  async function creerTontine(evenement) {
    evenement.preventDefault();
    setChargement(true);
    setErreur("");
    try {
      const { data } = await clientApi.post("/tontines/", {
        nom: nom.trim(),
        montant_cotisation: Number(montant),
        frequence,
        nombre_mains_total: Number(nombreMains),
        mode_passage: "ordre_fixe",
        pourcentage_reserve: Number(pourcentageReserve),
        date_debut: dateDebut,
      });
      naviguer(`/tontines/${data.id}`);
    } catch (erreurCreation) {
      setErreur(messageErreur(erreurCreation));
    } finally {
      setChargement(false);
    }
  }

  const classesChamp = "mt-2 w-full rounded-xl border border-bordure-claire bg-noir-clair px-4 py-3 text-texte outline-none focus:border-accent";

  return (
    <main className="min-h-screen bg-noir px-5 py-8 text-texte">
      <section className="mx-auto max-w-2xl">
        <Link to="/tableau-de-bord" className="text-sm text-texte-doux hover:text-accent">← Mes tontines</Link>
        <div className="mt-6 rounded-3xl border border-bordure bg-surface p-7 md:p-10">
          <p className="text-xs font-bold uppercase tracking-[0.2em] text-accent">Nouvelle tontine</p>
          <h1 className="mt-2 text-3xl font-extrabold">Créer votre groupe</h1>
          <p className="mt-3 text-sm leading-6 text-texte-doux">
            Votre compte deviendra président. L’offre Freemium permet jusqu’à 10 membres actifs.
          </p>

          <form onSubmit={creerTontine} className="mt-8 grid gap-5 md:grid-cols-2">
            <label className="text-sm font-semibold md:col-span-2">
              Nom de la tontine
              <input className={classesChamp} value={nom} onChange={(e) => setNom(e.target.value)} maxLength={150} required />
            </label>
            <label className="text-sm font-semibold">
              Cotisation par main (FCFA)
              <input className={classesChamp} type="number" min="1" step="1" value={montant} onChange={(e) => setMontant(e.target.value)} required />
            </label>
            <label className="text-sm font-semibold">
              Fréquence
              <select className={classesChamp} value={frequence} onChange={(e) => setFrequence(e.target.value)}>
                <option value="hebdomadaire">Hebdomadaire</option>
                <option value="mensuelle">Mensuelle</option>
              </select>
            </label>
            <label className="text-sm font-semibold">
              Nombre de mains prévu
              <input className={classesChamp} type="number" min="1" max="32767" step="1" value={nombreMains} onChange={(e) => setNombreMains(e.target.value)} required />
            </label>
            <label className="text-sm font-semibold">
              Contribution réserve (%)
              <input className={classesChamp} type="number" min="0" max="100" step="1" value={pourcentageReserve} onChange={(e) => setPourcentageReserve(e.target.value)} required />
            </label>
            <label className="text-sm font-semibold md:col-span-2">
              Date de début
              <input className={classesChamp} type="date" value={dateDebut} onChange={(e) => setDateDebut(e.target.value)} required />
            </label>

            {erreur && (
              <p role="alert" className="rounded-xl border border-danger/40 bg-danger/10 p-4 text-sm text-red-300 md:col-span-2">
                {erreur}
              </p>
            )}
            <button
              type="submit"
              disabled={chargement}
              className="rounded-xl bg-gradient-to-br from-accent-clair to-accent px-5 py-3.5 font-bold text-noir hover:brightness-110 disabled:opacity-50 md:col-span-2"
            >
              {chargement ? "Création…" : "Créer ma tontine Freemium"}
            </button>
          </form>
        </div>
      </section>
    </main>
  );
}
