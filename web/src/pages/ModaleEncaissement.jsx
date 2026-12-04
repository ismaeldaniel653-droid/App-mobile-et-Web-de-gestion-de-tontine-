import { useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { clientApi } from "../api/clientApi.js";

function messageErreur(erreur) {
  const donnees = erreur.response?.data;
  if (typeof donnees?.erreur === "string") {
    return donnees.erreur;
  }
  if (typeof donnees?.detail === "string") {
    return donnees.detail;
  }
  return "Le paiement n’a pas pu être enregistré.";
}

export default function ModaleEncaissement({ tontineId, membre }) {
  const clientRequete = useQueryClient();
  const [ouverte, setOuverte] = useState(false);
  const [montant, setMontant] = useState(
    String(Math.max(0, membre.montant_du - membre.montant_paye)),
  );
  const [mode, setMode] = useState("cash");
  const [tentativePaiement, setTentativePaiement] = useState(null);
  const [recu, setRecu] = useState(null);
  const [chargement, setChargement] = useState(false);
  const [erreur, setErreur] = useState("");

  if (
    !membre.cotisation_id
    || membre.montant_paye >= membre.montant_du
  ) {
    return null;
  }

  async function enregistrer(evenement) {
    evenement.preventDefault();
    setChargement(true);
    setErreur("");
    const montantNumerique = Number(montant);
    const tentative = tentativePaiement
      && tentativePaiement.montant === montantNumerique
      && tentativePaiement.mode === mode
      ? tentativePaiement
      : {
        cle: window.crypto.randomUUID(),
        montant: montantNumerique,
        mode,
      };
    setTentativePaiement(tentative);
    try {
      const { data } = await clientApi.post(
        `/tontines/${tontineId}/cotisations/${membre.cotisation_id}/paiements/`,
        { montant: montantNumerique, mode },
        { headers: { "Idempotency-Key": tentative.cle } },
      );
      setRecu(data);
      setTentativePaiement(null);
      await clientRequete.invalidateQueries({ queryKey: ["tontine", String(tontineId)] });
    } catch (erreurPaiement) {
      setErreur(messageErreur(erreurPaiement));
    } finally {
      setChargement(false);
    }
  }

  const messageWhatsApp = recu
    ? `Reçu Vakoa ${recu.code_verification} : ${recu.montant.toLocaleString("fr-FR")} FCFA pour ${recu.nom_membre}, cycle ${recu.numero_cycle}.`
    : "";

  return (
    <>
      <button
        type="button"
        onClick={() => {
          setRecu(null);
          setErreur("");
          if (!tentativePaiement) {
            setMontant(String(Math.max(0, membre.montant_du - membre.montant_paye)));
          }
          setOuverte(true);
        }}
        className="rounded-lg border border-accent/40 px-3 py-1.5 text-xs font-semibold text-accent hover:bg-accent/10"
      >
        Encaisser
      </button>

      {ouverte && (
        <div className="fixed inset-0 z-50 grid place-items-center overflow-y-auto bg-black/80 p-4" role="presentation" onMouseDown={(e) => {
          if (e.target === e.currentTarget) setOuverte(false);
        }}>
          <section
            role="dialog"
            aria-modal="true"
            aria-labelledby="titre-encaissement"
            className="w-full max-w-md rounded-2xl border border-bordure-claire bg-surface p-6 shadow-doux"
          >
            <div className="flex items-start justify-between gap-4">
              <div>
                <p className="text-xs text-texte-doux">Encaissement pour</p>
                <h2 id="titre-encaissement" className="mt-1 text-xl font-bold">{membre.nom}</h2>
              </div>
              <button type="button" onClick={() => setOuverte(false)} className="text-2xl leading-none text-texte-doux hover:text-texte" aria-label="Fermer">
                ×
              </button>
            </div>

            {!recu ? (
              <form onSubmit={enregistrer} className="mt-6 space-y-4">
                <label className="block text-sm font-semibold">
                  Montant reçu (FCFA)
                  <input
                    type="number"
                    min="1"
                    max={membre.montant_du - membre.montant_paye}
                    step="1"
                    value={montant}
                    onChange={(e) => setMontant(e.target.value)}
                    required
                    className="mt-2 w-full rounded-xl border border-bordure-claire bg-noir-clair px-4 py-3 text-texte outline-none focus:border-accent"
                  />
                </label>
                <label className="block text-sm font-semibold">
                  Mode de paiement
                  <select value={mode} onChange={(e) => setMode(e.target.value)} className="mt-2 w-full rounded-xl border border-bordure-claire bg-noir-clair px-4 py-3 text-texte">
                    <option value="cash">Espèces</option>
                    <option value="momo">Mobile Money (saisi hors plateforme)</option>
                    <option value="orange_money">Orange Money (saisi hors plateforme)</option>
                  </select>
                </label>
                {erreur && <p role="alert" className="rounded-lg border border-danger/40 bg-danger/10 p-3 text-sm text-red-300">{erreur}</p>}
                <p className="text-xs leading-5 text-texte-faible">
                  Cet enregistrement constate un montant déjà encaissé hors de l’application.
                </p>
                <button type="submit" disabled={chargement} className="w-full rounded-xl bg-gradient-to-br from-accent-clair to-accent px-5 py-3 font-bold text-noir disabled:opacity-50">
                  {chargement ? "Enregistrement…" : "Enregistrer le paiement"}
                </button>
              </form>
            ) : (
              <div className="mt-6 rounded-xl border border-succes/30 bg-succes/10 p-5">
                <p className="text-xs font-semibold uppercase tracking-wider text-green-300">Paiement enregistré</p>
                <p className="mt-3 text-2xl font-extrabold">{recu.montant.toLocaleString("fr-FR")} FCFA</p>
                <p className="mt-2 text-sm text-texte-doux">Reçu vérifiable : <b className="font-mono tracking-widest text-accent">{recu.code_verification}</b></p>
                <p className="mt-1 text-xs text-texte-faible">{new Date(recu.date).toLocaleString("fr-FR")}</p>
                <a
                  href={`https://wa.me/?text=${encodeURIComponent(messageWhatsApp)}`}
                  target="_blank"
                  rel="noreferrer"
                  className="mt-5 inline-flex rounded-lg border border-bordure-claire px-4 py-2 text-sm font-semibold hover:border-accent/50"
                >
                  Partager le reçu sur WhatsApp
                </a>
                <button type="button" onClick={() => setOuverte(false)} className="ml-3 text-sm text-texte-doux hover:text-texte">Fermer</button>
              </div>
            )}
          </section>
        </div>
      )}
    </>
  );
}
