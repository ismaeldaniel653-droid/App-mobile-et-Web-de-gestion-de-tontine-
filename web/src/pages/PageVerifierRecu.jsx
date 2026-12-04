import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { Link } from "react-router-dom";
import { clientApi } from "../api/clientApi.js";

export default function PageVerifierRecu() {
  const [tontineId, setTontineId] = useState("");
  const [code, setCode] = useState("");
  const [resultat, setResultat] = useState(null);
  const [chargement, setChargement] = useState(false);
  const [erreur, setErreur] = useState("");
  const { data: tontines = [], isPending } = useQuery({
    queryKey: ["mes-tontines"],
    queryFn: async () => (await clientApi.get("/tontines/")).data,
  });

  async function verifier(evenement) {
    evenement.preventDefault();
    setChargement(true);
    setErreur("");
    setResultat(null);
    try {
      const { data } = await clientApi.get(`/tontines/${tontineId}/recu/verifier/`, {
        params: { code },
      });
      setResultat(data);
    } catch (erreurVerification) {
      setErreur(
        erreurVerification.response?.status === 403
          ? "Vous n’êtes pas membre actif de cette tontine."
          : "La vérification du reçu est momentanément indisponible.",
      );
    } finally {
      setChargement(false);
    }
  }

  return (
    <main className="grid min-h-screen place-items-center bg-noir px-5 py-10 text-texte">
      <section className="w-full max-w-lg rounded-3xl border border-bordure bg-surface p-7 shadow-doux md:p-10">
        <Link to="/tableau-de-bord" className="text-sm text-texte-doux hover:text-accent">← Mes tontines</Link>
        <p className="mt-8 text-xs font-bold uppercase tracking-[0.2em] text-accent">Reçu vérifiable</p>
        <h1 className="mt-2 text-3xl font-extrabold">Vérifier un reçu</h1>
        <p className="mt-3 text-sm leading-6 text-texte-doux">
          Choisissez la tontine concernée et saisissez le code à six caractères du reçu.
        </p>

        <form onSubmit={verifier} className="mt-7 space-y-5">
          <label className="block text-sm font-semibold">
            Tontine
            <select
              value={tontineId}
              onChange={(e) => setTontineId(e.target.value)}
              disabled={isPending}
              required
              className="mt-2 w-full rounded-xl border border-bordure-claire bg-noir-clair px-4 py-3 text-texte"
            >
              <option value="">Sélectionner une tontine</option>
              {tontines.map((tontine) => (
                <option key={tontine.id} value={tontine.id}>{tontine.nom}</option>
              ))}
            </select>
          </label>
          <label className="block text-sm font-semibold">
            Code du reçu
            <input
              value={code}
              onChange={(e) => setCode(e.target.value.toUpperCase().replace(/[^A-F0-9]/g, "").slice(0, 6))}
              required
              minLength={6}
              maxLength={6}
              autoComplete="off"
              className="mt-2 w-full rounded-xl border border-bordure-claire bg-noir-clair px-4 py-3 text-center font-mono text-xl tracking-[0.35em] text-accent outline-none focus:border-accent"
              placeholder="ABC123"
            />
          </label>
          {erreur && <p role="alert" className="rounded-xl border border-danger/40 bg-danger/10 p-3 text-sm text-red-300">{erreur}</p>}
          <button
            type="submit"
            disabled={chargement || code.length !== 6 || !tontineId}
            className="w-full rounded-xl bg-gradient-to-br from-accent-clair to-accent px-5 py-3.5 font-bold text-noir disabled:opacity-50"
          >
            {chargement ? "Vérification…" : "Vérifier l’authenticité"}
          </button>
        </form>

        {resultat && (
          resultat.valide ? (
            <div role="status" className="mt-6 rounded-xl border border-succes/40 bg-succes/10 p-5">
              <p className="font-bold text-green-300">✓ Reçu authentique</p>
              <p className="mt-3 text-sm">{resultat.recu.nom_tontine} · cycle {resultat.recu.numero_cycle}</p>
              <p className="mt-1 text-sm text-texte-doux">{resultat.recu.nom_membre} · {resultat.recu.montant.toLocaleString("fr-FR")} FCFA</p>
              <p className="mt-1 text-xs text-texte-faible">{new Date(resultat.recu.date).toLocaleString("fr-FR")}</p>
            </div>
          ) : (
            <p role="alert" className="mt-6 rounded-xl border border-danger/40 bg-danger/10 p-4 text-sm text-red-300">
              Ce code ne correspond à aucun reçu vérifiable de cette tontine.
            </p>
          )
        )}
      </section>
    </main>
  );
}
