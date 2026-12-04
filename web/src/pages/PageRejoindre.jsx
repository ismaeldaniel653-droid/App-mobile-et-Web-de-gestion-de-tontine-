import { useQuery } from "@tanstack/react-query";
import { Link, useParams } from "react-router-dom";
import { clientApi } from "../api/clientApi.js";
import EcranConnexion from "./EcranConnexion.jsx";

export default function PageRejoindre() {
  const { jeton } = useParams();
  const { data, isPending, isError } = useQuery({
    queryKey: ["apercu-invitation", jeton],
    queryFn: async () => {
      const reponse = await clientApi.get(
        `/tontines/invitations/${encodeURIComponent(jeton)}/`,
      );
      return reponse.data;
    },
    retry: false,
    staleTime: 30_000,
  });

  return (
    <main className="grid min-h-screen place-items-center bg-noir px-5 py-10 text-texte">
      <section className="w-full max-w-xl rounded-3xl border border-bordure bg-surface p-7 shadow-doux md:p-10">
        <Link to="/" className="inline-flex items-center gap-2 text-lg font-black text-texte">
          <span className="grid h-8 w-8 place-items-center rounded-lg border border-bordure-claire bg-surface-clair text-accent">
            V
          </span>
          vakoa<span className="-ml-2 text-accent">.</span>
        </Link>

        <p className="mt-8 text-xs font-bold uppercase tracking-[0.2em] text-accent">
          Invitation à rejoindre
        </p>
        {isPending ? (
          <p role="status" className="mt-4 text-texte-doux">Vérification de votre invitation…</p>
        ) : isError ? (
          <div className="mt-4 rounded-xl border border-danger/40 bg-danger/10 p-4 text-sm text-red-300" role="alert">
            Cette invitation est invalide, expirée ou a déjà été utilisée.
          </div>
        ) : (
          <>
            <h1 className="mt-3 text-3xl font-extrabold tracking-tight">{data.nom_tontine}</h1>
            <p className="mt-3 leading-6 text-texte-doux">
              Cotisation de <b className="text-texte">{data.montant_cotisation.toLocaleString("fr-FR")} FCFA</b>
              {" "}· fréquence {data.frequence} · offre {data.offre}
            </p>
            <p className="mt-5 border-l-2 border-accent pl-4 text-sm leading-6 text-texte-doux">
              Connectez-vous ou créez votre compte avec votre numéro de téléphone pour
              rejoindre ce groupe.
            </p>
            <EcranConnexion jetonInvitation={jeton} />
          </>
        )}
      </section>
    </main>
  );
}
