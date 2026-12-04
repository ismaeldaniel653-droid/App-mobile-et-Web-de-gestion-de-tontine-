import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { clientApi } from "../api/clientApi.js";

function formaterMontant(montant) {
  return `${Number(montant || 0).toLocaleString("fr-FR")} FCFA`;
}

export default function MesTontines() {
  const { data: tontines = [], isPending, isError, error } = useQuery({
    queryKey: ["mes-tontines"],
    queryFn: async () => (await clientApi.get("/tontines/")).data,
  });

  return (
    <main className="min-h-screen bg-noir text-texte">
      <div className="mx-auto max-w-6xl px-5 py-8 md:px-8">
        <header className="flex items-center justify-between border-b border-bordure pb-5">
          <Link to="/" className="text-xl font-black text-texte">vakoa<span className="text-accent">.</span></Link>
          <Link to="/" className="text-sm text-texte-doux hover:text-accent">Retour à l’accueil</Link>
        </header>

        <section className="py-10">
          <div className="flex flex-wrap items-end justify-between gap-5">
            <div>
              <p className="text-xs font-bold uppercase tracking-[0.2em] text-accent">Espace membre</p>
              <h1 className="mt-2 text-3xl font-extrabold tracking-tight md:text-4xl">Mes tontines</h1>
              <p className="mt-2 text-sm text-texte-doux">Retrouvez les groupes auxquels vous participez.</p>
            </div>
            <Link to="/tontines/nouvelle" className="rounded-xl bg-gradient-to-br from-accent-clair to-accent px-5 py-3 text-sm font-bold text-noir">
              Créer une tontine
            </Link>
          </div>

          {isPending && <p role="status" className="mt-10 text-texte-doux">Chargement de vos tontines…</p>}
          {isError && (
            <p role="alert" className="mt-8 rounded-xl border border-danger/40 bg-danger/10 p-4 text-sm text-red-300">
              {error.response?.status === 401
                ? "Votre session a expiré. Reconnectez-vous pour consulter vos tontines."
                : "Impossible de charger vos tontines pour le moment."}
            </p>
          )}
          {!isPending && !isError && tontines.length === 0 && (
            <div className="mt-10 rounded-2xl border border-bordure bg-surface p-8 text-center">
              <h2 className="text-lg font-bold">Aucune tontine pour le moment</h2>
              <p className="mt-2 text-sm text-texte-doux">Rejoignez une tontine à partir de son lien d’invitation.</p>
            </div>
          )}

          {!isPending && !isError && tontines.length > 0 && (
            <div className="mt-8 grid gap-4 md:grid-cols-2 xl:grid-cols-3">
              {tontines.map((tontine) => (
                <article key={tontine.id} className="rounded-2xl border border-bordure bg-surface p-6 transition hover:border-accent/50">
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <p className="text-xs text-texte-doux">{tontine.nombre_membres_actifs ?? "—"} membres actifs</p>
                      <h2 className="mt-1 text-xl font-bold">{tontine.nom}</h2>
                    </div>
                    <span className={`rounded-full border px-3 py-1 text-[11px] font-bold ${
                      tontine.offre === "pro"
                        ? "border-accent/40 bg-accent/10 text-accent"
                        : "border-bordure-claire text-texte-doux"
                    }`}>
                      {tontine.offre === "pro" ? "Pro" : "Freemium"}
                    </span>
                  </div>
                  <div className="mt-6 border-t border-bordure pt-4">
                    <p className="text-xs text-texte-faible">Cotisation par membre</p>
                    <p className="mt-1 font-semibold">{formaterMontant(tontine.montant_cotisation)}</p>
                    <p className="mt-1 text-sm capitalize text-texte-doux">{tontine.frequence}</p>
                    <p className="mt-3 text-xs capitalize text-texte-doux">Votre rôle : {tontine.role_utilisateur || "membre"}</p>
                  </div>
                  <Link to={`/tontines/${tontine.id}`} className="mt-6 inline-flex font-semibold text-accent hover:underline">
                    Voir le tableau de bord →
                  </Link>
                </article>
              ))}
            </div>
          )}
        </section>
      </div>
    </main>
  );
}
