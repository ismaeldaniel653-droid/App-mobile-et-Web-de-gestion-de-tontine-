import { useEffect, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Link, useParams } from "react-router-dom";
import { clientApi } from "../api/clientApi.js";
import ModaleEncaissement from "./ModaleEncaissement.jsx";

const statuts = {
  paye: ["Payé", "border-succes/40 bg-succes/10 text-green-300"],
  partiel: ["Partiel", "border-accent/40 bg-accent/10 text-accent"],
  en_retard: ["En retard", "border-danger/40 bg-danger/10 text-red-300"],
  absent: ["Absent", "border-danger/40 bg-danger/10 text-red-300"],
  a_venir: ["À venir", "border-bordure-claire bg-noir-clair text-texte-doux"],
};

function formaterMontant(montant) {
  return `${Number(montant || 0).toLocaleString("fr-FR")} FCFA`;
}

function Indicateur({ titre, valeur, detail }) {
  return (
    <article className="rounded-2xl border border-bordure bg-surface p-5">
      <p className="text-xs text-texte-doux">{titre}</p>
      <p className="mt-2 text-xl font-extrabold">{valeur}</p>
      {detail && <p className="mt-1 text-xs text-texte-faible">{detail}</p>}
    </article>
  );
}

export default function DetailTontine() {
  const { id } = useParams();
  const clientRequete = useQueryClient();
  const [enLigne, setEnLigne] = useState(() => navigator.onLine);
  const [erreurExport, setErreurExport] = useState("");
  const [adhesionDefaillanteId, setAdhesionDefaillanteId] = useState("");
  const [modeRepartition, setModeRepartition] = useState("egal");
  const [simulation, setSimulation] = useState(null);
  const [erreurSimulation, setErreurSimulation] = useState("");
  const [simulationEnCours, setSimulationEnCours] = useState(false);
  const [motifDefaut, setMotifDefaut] = useState("");
  const [declaration, setDeclaration] = useState(null);
  const [erreurDeclaration, setErreurDeclaration] = useState("");
  const [erreurDecision, setErreurDecision] = useState("");
  const [ponctionEnCours, setPonctionEnCours] = useState(null);
  const [declarationEnCours, setDeclarationEnCours] = useState(false);
  // --- INVITATION ---
  const [lienInvitation, setLienInvitation] = useState("");
  const [invitationEnCours, setInvitationEnCours] = useState(false);
  const [erreurInvitation, setErreurInvitation] = useState("");

  useEffect(() => {
    const actualiserEtat = () => setEnLigne(navigator.onLine);
    window.addEventListener("online", actualiserEtat);
    window.addEventListener("offline", actualiserEtat);
    return () => {
      window.removeEventListener("online", actualiserEtat);
      window.removeEventListener("offline", actualiserEtat);
    };
  }, []);
  const { data, isPending, isError, error } = useQuery({
    queryKey: ["tontine", id],
    queryFn: async () => (await clientApi.get(`/tontines/${id}/`)).data,
  });
  const demandesPonctionQuery = useQuery({
    queryKey: ["ponctions", id],
    queryFn: async () => (await clientApi.get(`/tontines/${id}/couverture/ponctions/`)).data,
    enabled: data?.role_utilisateur === "president",
  });

  if (isPending) {
    return <main className="min-h-screen bg-noir p-8 text-texte-doux" role="status">Chargement du tableau de bord…</main>;
  }
  if (isError) {
    return (
      <main className="min-h-screen bg-noir p-8 text-texte">
        <p role="alert" className="mx-auto max-w-3xl rounded-xl border border-danger/40 bg-danger/10 p-4 text-red-300">
          {error.response?.status === 404
            ? "Tontine introuvable ou accès non autorisé."
            : "Impossible de charger les informations de cette tontine."}
        </p>
        <Link to="/tableau-de-bord" className="mx-auto mt-5 block max-w-3xl text-accent">Retour à mes tontines</Link>
      </main>
    );
  }

  const cycle = data.cycle_actuel;
  const progression = cycle?.montant_a_verser
    ? Math.min(100, Math.round((cycle.montant_encaisse / cycle.montant_a_verser) * 100))
    : 0;
  const reserve = data.caisse_reserve ?? 0;
  const totalMembres = data.membres?.length ?? 0;
  const totalPayes = data.membres?.filter((membre) => membre.statut_cotisation === "paye").length ?? 0;
  const totalRetards = data.membres?.filter((membre) => membre.statut_cotisation === "en_retard").length ?? 0;
  const peutExporter = data.offre === "pro"
    && ["president", "tresorier"].includes(data.role_utilisateur);
  const membresAvecReste = data.membres?.filter(
    (membre) => membre.montant_paye < membre.montant_du,
  ) ?? [];

  async function exporterCotisations() {
    setErreurExport("");
    try {
      const { data: fichier } = await clientApi.get(
        `/tontines/${id}/export/cotisations.csv`,
        { responseType: "blob" },
      );
      const urlFichier = URL.createObjectURL(fichier);
      const lien = document.createElement("a");
      lien.href = urlFichier;
      lien.download = `tontine-${id}-cotisations.csv`;
      document.body.appendChild(lien);
      lien.click();
      lien.remove();
      window.setTimeout(() => URL.revokeObjectURL(urlFichier), 1000);
    } catch (erreur) {
      setErreurExport(
        erreur.response?.status === 403
          ? "L’export est réservé aux rôles autorisés des tontines Pro."
          : "Impossible de générer l’export pour le moment.",
      );
    }
  }

  async function imprimerCotisations() {
    setErreurExport("");
    const fenetre = window.open("", "_blank");
    if (!fenetre) {
      setErreurExport("Autorisez les fenêtres contextuelles pour préparer le relevé PDF.");
      return;
    }
    fenetre.opener = null;
    try {
      const { data: contenu } = await clientApi.get(
        `/tontines/${id}/export/cotisations/imprimer/`,
        { responseType: "text" },
      );
      const urlFichier = URL.createObjectURL(
        new Blob([contenu], { type: "text/html;charset=utf-8" }),
      );
      fenetre.addEventListener("load", () => {
        fenetre.focus();
        fenetre.print();
        window.setTimeout(() => URL.revokeObjectURL(urlFichier), 60000);
      }, { once: true });
      fenetre.location.replace(urlFichier);
    } catch (erreur) {
      fenetre.close();
      setErreurExport(
        erreur.response?.status === 403
          ? "L’export est réservé aux rôles autorisés des tontines Pro."
          : "Impossible de préparer le relevé imprimable pour le moment.",
      );
    }
  }

  async function simulerCouverture(event) {
    event.preventDefault();
    setErreurSimulation("");
    setSimulation(null);
    setSimulationEnCours(true);
    try {
      const { data: resultat } = await clientApi.post(
        `/tontines/${id}/couverture/simuler/`,
        {
          cycle_id: cycle.id,
          adhesion_id: Number(adhesionDefaillanteId),
          mode_repartition: modeRepartition,
        },
      );
      setSimulation(resultat);
    } catch (erreur) {
      setErreurSimulation(
        erreur.response?.data?.erreur
          || "Impossible de simuler la couverture pour le moment.",
      );
    } finally {
      setSimulationEnCours(false);
    }
  }

  async function declarerDefaut(event) {
    event.preventDefault();
    setErreurDeclaration("");
    setDeclaration(null);
    setDeclarationEnCours(true);
    try {
      const { data: resultat } = await clientApi.post(
        `/tontines/${id}/defauts/`,
        {
          cycle_id: cycle.id,
          adhesion_id: Number(adhesionDefaillanteId),
          mode_repartition: modeRepartition,
          motif: motifDefaut.trim(),
        },
      );
      setDeclaration(resultat);
      setSimulation(null);
      await Promise.all([
        clientRequete.invalidateQueries({ queryKey: ["tontine", id] }),
        clientRequete.invalidateQueries({ queryKey: ["ponctions", id] }),
      ]);
    } catch (erreur) {
      setErreurDeclaration(
        erreur.response?.data?.erreur
          || "Impossible d’enregistrer la déclaration pour le moment.",
      );
    } finally {
      setDeclarationEnCours(false);
    }
  }

  async function deciderPonction(demandeId, decision) {
    if (decision === "refuser" && !window.confirm("Refuser cette demande de ponction de réserve ?")) {
      return;
    }
    setErreurDecision("");
    setPonctionEnCours(demandeId);
    try {
      await clientApi.post(
        `/tontines/${id}/couverture/ponctions/${demandeId}/decision/`,
        { decision },
      );
      await Promise.all([
        demandesPonctionQuery.refetch(),
        clientRequete.invalidateQueries({ queryKey: ["tontine", id] }),
      ]);
    } catch (erreur) {
      setErreurDecision(
        erreur.response?.data?.erreur
          || "Impossible d’enregistrer cette décision.",
      );
    } finally {
      setPonctionEnCours(null);
    }
  }

  async function creerInvitation() {
    setErreurInvitation("");
    setInvitationEnCours(true);
    try {
      const { data: invitation } = await clientApi.post(
        `/tontines/${id}/invitations/`,
        { role_propose: "membre" }
      );
      const jeton = invitation.jeton || invitation.token || invitation.id;
      const lien = `${window.location.origin}/rejoindre/${jeton}`;
      setLienInvitation(lien);
      try {
        await navigator.clipboard.writeText(lien);
      } catch {}
    } catch (erreur) {
      setErreurInvitation(
        erreur.response?.data?.erreur || "Impossible de créer le lien d'invitation."
      );
    } finally {
      setInvitationEnCours(false);
    }
  }

  return (
    <main className="min-h-screen bg-noir text-texte">
      <div className="mx-auto max-w-7xl px-5 py-8 md:px-8">
        {!enLigne && (
          <p role="status" className="mb-5 rounded-xl border border-accent/40 bg-accent/10 px-4 py-3 text-sm text-accent">
            Vous êtes hors ligne. Les informations affichées peuvent ne pas être à jour.
          </p>
        )}
        <header className="flex flex-wrap items-center justify-between gap-4 border-b border-bordure pb-5">
          <div>
            <Link to="/tableau-de-bord" className="text-sm text-texte-doux hover:text-accent">← Mes tontines</Link>
            <h1 className="mt-3 text-3xl font-extrabold tracking-tight">{data.nom}</h1>
            <p className="mt-1 text-sm capitalize text-texte-doux">
              {data.offre} · {data.frequence} · Cotisation {formaterMontant(data.montant_cotisation)}
            </p>
          </div>
          <span className="rounded-full border border-bordure-claire px-4 py-2 text-xs font-semibold capitalize text-texte-doux">
            Votre rôle : {data.role_utilisateur}
          </span>
          <Link to="/verifier-recu" className="rounded-lg border border-bordure-claire px-3 py-2 text-xs font-semibold text-texte-doux hover:border-accent/50 hover:text-accent">
            Vérifier un reçu
          </Link>
          {data.role_utilisateur === "president" && (
            <button
              type="button"
              onClick={creerInvitation}
              disabled={invitationEnCours}
              className="rounded-lg bg-accent px-3 py-2 text-xs font-bold text-noir disabled:opacity-50"
            >
              {invitationEnCours ? "Création…" : "Créer un lien d'invitation"}
            </button>
          )}
          {peutExporter && (
            <>
              <button type="button" onClick={exporterCotisations} className="rounded-lg border border-accent/40 px-3 py-2 text-xs font-semibold text-accent hover:bg-accent/10">
                Exporter les cotisations CSV
              </button>
              <button type="button" onClick={imprimerCotisations} className="rounded-lg border border-bordure-claire px-3 py-2 text-xs font-semibold text-texte-doux hover:border-accent/50 hover:text-accent">
                Imprimer / enregistrer en PDF
              </button>
            </>
          )}
        </header>

        {data.role_utilisateur === "president" && (
          <div className="mt-4 rounded-xl border border-accent/40 bg-accent/10 p-4">
            <p className="text-sm font-bold">Partager la tontine</p>
            <p className="mt-1 text-xs text-texte-doux">
              Ne partage plus /tontines/{id}, ça bloque les autres. Partage le lien d'invitation.
            </p>
            {lienInvitation ? (
              <>
                <p className="mt-3 break-all rounded-lg bg-noir px-3 py-2 text-xs">{lienInvitation}</p>
                <p className="mt-2 text-xs text-green-300">Lien copié ! Envoie-le sur WhatsApp.</p>
              </>
            ) : (
              <p className="mt-2 text-xs text-texte-doux">Clique sur "Créer un lien d'invitation" pour générer le lien.</p>
            )}
            {erreurInvitation && <p role="alert" className="mt-2 text-xs text-red-300">{erreurInvitation}</p>}
          </div>
        )}

        <section className="py-8">
          {erreurExport && <p role="alert" className="mb-5 rounded-xl border border-danger/40 bg-danger/10 p-4 text-sm text-red-300">{erreurExport}</p>}
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <Indicateur titre="Cycle en cours" valeur={cycle ? `Cycle ${cycle.numero}` : "Aucun cycle"} detail={cycle ? `Échéance : ${cycle.date_limite}` : "Aucun cycle ouvert ou à venir"} />
            <Indicateur titre="Caisse du cycle" valeur={formaterMontant(cycle?.montant_encaisse)} detail={cycle ? `${progression}% de ${formaterMontant(cycle.montant_a_verser)}` : "Pas encore de données"} />
            <Indicateur titre="Caisse de réserve" valeur={formaterMontant(reserve)} detail={`${data.pourcentage_reserve}% de contribution configurée`} />
            <Indicateur titre="Cotisations reçues" valeur={`${totalPayes} / ${totalMembres}`} detail={`${totalRetards} en retard`} />
          </div>

          {data.role_utilisateur === "president" && (
            <section className="mt-6 rounded-2xl border border-bordure bg-surface p-5">
              <h2 className="font-bold">Demandes de ponction de réserve</h2>
              {demandesPonctionQuery.isPending ? (
                <p className="mt-3 text-sm text-texte-doux" role="status">Chargement des demandes…</p>
              ) : demandesPonctionQuery.isError ? (
                <p className="mt-3 text-sm text-red-300" role="alert">Impossible de charger les demandes de validation.</p>
              ) : demandesPonctionQuery.data.length === 0 ? (
                <p className="mt-3 text-sm text-texte-doux">Aucune demande en attente.</p>
              ) : (
                <ul className="mt-4 space-y-3">
                  {demandesPonctionQuery.data.map((demande) => (
                    <li key={demande.id} className="rounded-xl border border-bordure-claire p-4">
                      <p className="font-semibold">{formaterMontant(demande.montant)} · Cycle {demande.cycle_numero}</p>
                      <p className="mt-1 text-sm text-texte-doux">
                        Défaut de {demande.nom_membre} · proposée par {demande.nom_proposant}
                      </p>
                      <p className="mt-2 text-sm">{demande.motif}</p>
                      <div className="mt-3 flex gap-2">
                        <button
                          type="button"
                          disabled={ponctionEnCours === demande.id}
                          onClick={() => deciderPonction(demande.id, "approuver")}
                          className="rounded-lg bg-accent px-3 py-2 text-xs font-bold text-noir disabled:opacity-50"
                        >
                          Approuver
                        </button>
                        <button
                          type="button"
                          disabled={ponctionEnCours === demande.id}
                          onClick={() => deciderPonction(demande.id, "refuser")}
                          className="rounded-lg border border-danger/40 px-3 py-2 text-xs font-semibold text-red-300 disabled:opacity-50"
                        >
                          Refuser
                        </button>
                      </div>
                    </li>
                  ))}
                </ul>
              )}
              {erreurDecision && <p role="alert" className="mt-3 text-sm text-red-300">{erreurDecision}</p>}
            </section>
          )}

          {cycle && data.role_utilisateur === "tresorier" && (
            <section className="mt-6 rounded-2xl border border-bordure bg-surface p-5">
              <h2 className="font-bold">Simuler la couverture d’un défaut</h2>
              <p className="mt-1 text-sm text-texte-doux">
                Estimez l’usage de la réserve puis la répartition du reste. Cette simulation ne modifie aucun solde et n’enregistre aucun mouvement.
              </p>
              {membresAvecReste.length === 0 ? (
                <p className="mt-4 text-sm text-texte-doux">Aucun membre avec un reste à payer dans ce cycle.</p>
              ) : (
                <form onSubmit={simulerCouverture} className="mt-4 flex flex-wrap items-end gap-3">
                  <label className="grid gap-2 text-xs text-texte-doux">
                    Membre en défaut
                    <select
                      required
                      value={adhesionDefaillanteId}
                      onChange={(event) => {
                        setAdhesionDefaillanteId(event.target.value);
                        setSimulation(null);
                        setDeclaration(null);
                      }}
                      className="min-w-52 rounded-lg border border-bordure-claire bg-noir px-3 py-2 text-sm text-texte"
                    >
                      <option value="">Choisir un membre</option>
                      {membresAvecReste.map((membre) => (
                        <option key={membre.adhesion_id} value={membre.adhesion_id}>{membre.nom}</option>
                      ))}
                    </select>
                  </label>
                  <label className="grid gap-2 text-xs text-texte-doux">
                    Répartition du solde
                    <select
                      value={modeRepartition}
                      onChange={(event) => {
                        setModeRepartition(event.target.value);
                        setSimulation(null);
                        setDeclaration(null);
                      }}
                      className="rounded-lg border border-bordure-claire bg-noir px-3 py-2 text-sm text-texte"
                    >
                      <option value="egal">À parts égales</option>
                      <option value="selon_mains">Selon le nombre de mains</option>
                    </select>
                  </label>
                  <button
                    type="submit"
                    disabled={simulationEnCours || !adhesionDefaillanteId}
                    className="rounded-lg bg-accent px-4 py-2 text-sm font-bold text-noir disabled:cursor-not-allowed disabled:opacity-50"
                  >
                    {simulationEnCours ? "Simulation…" : "Simuler"}
                  </button>
                </form>
              )}
              {erreurSimulation && <p role="alert" className="mt-4 text-sm text-red-300">{erreurSimulation}</p>}
              {simulation && (
                <div className="mt-5 rounded-xl border border-accent/30 bg-noir-clair p-4">
                  <p className="text-sm">
                    Manquant : <b>{formaterMontant(simulation.montant_manquant)}</b>
                    {" · "}Réserve utilisée : <b>{formaterMontant(simulation.reserve_utilisee)}</b>
                    {" · "}À répartir : <b>{formaterMontant(simulation.reste_a_repartir)}</b>
                  </p>
                  {simulation.repartitions.length > 0 && (
                    <ul className="mt-3 space-y-2 text-sm text-texte-doux">
                      {simulation.repartitions.map((part) => (
                        <li key={part.adhesion_id} className="flex justify-between gap-4">
                          <span>{part.nom} · {part.mains} main(s)</span>
                          <b className="text-texte">{formaterMontant(part.montant)}</b>
                        </li>
                      ))}
                    </ul>
                  )}
                  <p className="mt-3 text-xs text-texte-faible">
                    Simulation indicative uniquement : toute décision ou sortie de réserve reste à valider séparément par les responsables habilités.
                  </p>
                  <form onSubmit={declarerDefaut} className="mt-4 flex flex-wrap items-end gap-3">
                    <label className="grid min-w-64 flex-1 gap-2 text-xs text-texte-doux">
                      Motif de la déclaration
                      <input
                        required
                        maxLength={255}
                        value={motifDefaut}
                        onChange={(event) => setMotifDefaut(event.target.value)}
                        className="rounded-lg border border-bordure-claire bg-noir px-3 py-2 text-sm text-texte"
                      />
                    </label>
                    <button
                      type="submit"
                      disabled={declarationEnCours || !motifDefaut.trim()}
                      className="rounded-lg border border-accent/40 px-4 py-2 text-sm font-semibold text-accent disabled:opacity-50"
                    >
                      {declarationEnCours ? "Enregistrement…" : "Déclarer ce défaut"}
                    </button>
                  </form>
                </div>
              )}
              {erreurDeclaration && <p role="alert" className="mt-4 text-sm text-red-300">{erreurDeclaration}</p>}
              {declaration && (
                <div role="status" className="mt-5 rounded-xl border border-succes/30 bg-succes/10 p-4">
                  <p className="font-semibold text-green-300">
                    Défaut déclaré — {formaterMontant(declaration.montant_manquant)} manquants.
                  </p>
                  {declaration.demande_ponction ? (
                    <p className="mt-2 text-sm text-texte-doux">
                      Ponction de {formaterMontant(declaration.demande_ponction.montant)} en attente de décision du président. Aucune sortie de réserve n’a encore été enregistrée.
                    </p>
                  ) : (
                    <p className="mt-2 text-sm text-texte-doux">
                      Aucun retrait de réserve nécessaire ; les répartitions sont enregistrées.
                    </p>
                  )}
                  {declaration.repartitions.length > 0 && (
                    <ul className="mt-3 space-y-2 text-sm text-texte-doux">
                      {declaration.repartitions.map((part) => (
                        <li key={part.adhesion_id} className="flex justify-between gap-4">
                          <span>{part.nom} · {part.mains} main(s)</span>
                          <b className="text-texte">{formaterMontant(part.montant)}</b>
                        </li>
                      ))}
                    </ul>
                  )}
                </div>
              )}
            </section>
          )}

          {cycle && (
            <div className="mt-6 rounded-2xl border border-accent/30 bg-gradient-to-r from-[#1a1608] to-surface p-5">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <p className="text-xs text-texte-doux">Progression du cycle {cycle.numero}</p>
                  <p className="mt-1 font-semibold">{formaterMontant(cycle.montant_encaisse)} encaissés sur {formaterMontant(cycle.montant_a_verser)}</p>
                </div>
                {cycle.beneficiaire && (
                  <p className="text-sm text-texte-doux">
                    Bénéficiaire : <b className="text-accent">{cycle.beneficiaire.nom}</b>
                  </p>
                )}
              </div>
              <div className="mt-4 h-2 overflow-hidden rounded-full bg-noir-clair">
                <div className="h-full rounded-full bg-gradient-to-r from-accent to-accent-clair transition-all" style={{ width: `${progression}%` }} />
              </div>
            </div>
          )}

          <section className="mt-8 overflow-hidden rounded-2xl border border-bordure bg-surface">
            <div className="flex items-center justify-between border-b border-bordure px-5 py-4">
              <div>
                <h2 className="font-bold">Membres et cotisations</h2>
                <p className="mt-1 text-xs text-texte-doux">Données du cycle actuel · {totalMembres} membres actifs</p>
              </div>
            </div>
            {totalMembres === 0 ? (
              <p className="p-6 text-sm text-texte-doux">Aucun membre actif dans cette tontine.</p>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full min-w-[680px] text-left text-sm">
                  <thead className="bg-noir-clair text-[11px] uppercase tracking-wider text-texte-faible">
                    <tr>
                      <th className="px-5 py-3 font-semibold">Membre</th>
                      <th className="px-5 py-3 font-semibold">Rôle</th>
                      <th className="px-5 py-3 font-semibold">Mains</th>
                      <th className="px-5 py-3 font-semibold">Dû</th>
                      <th className="px-5 py-3 font-semibold">Payé</th>
                      <th className="px-5 py-3 font-semibold">Statut</th>
                      {data.role_utilisateur === "tresorier" && <th className="px-5 py-3 font-semibold">Action</th>}
                    </tr>
                  </thead>
                  <tbody>
                    {data.membres.map((membre) => {
                      const [libelle, style] = statuts[membre.statut_cotisation] || statuts.a_venir;
                      return (
                        <tr key={membre.id} className="border-t border-bordure">
                          <td className="px-5 py-4 font-medium">{membre.nom}</td>
                          <td className="px-5 py-4 capitalize text-texte-doux">{membre.role}</td>
                          <td className="px-5 py-4 text-texte-doux">{membre.mains}</td>
                          <td className="px-5 py-4">{formaterMontant(membre.montant_du)}</td>
                          <td className="px-5 py-4">{formaterMontant(membre.montant_paye)}</td>
                          <td className="px-5 py-4"><span className={`rounded-full border px-2.5 py-1 text-xs ${style}`}>{libelle}</span></td>
                          {data.role_utilisateur === "tresorier" && (
                            <td className="px-5 py-4">
                              <ModaleEncaissement tontineId={data.id} membre={membre} />
                            </td>
                          )}
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        </section>
      </div>
    </main>
  );
}
