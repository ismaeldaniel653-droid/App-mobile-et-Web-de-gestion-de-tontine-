import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { clientApi, enregistrerJetons } from "../api/clientApi.js";

function messageErreur(erreur) {
  const donnees = erreur.response?.data;
  if (typeof donnees?.erreur === "string") {
    return donnees.erreur;
  }
  if (typeof donnees?.detail === "string") {
    return donnees.detail;
  }
  if (donnees && typeof donnees === "object") {
    const premierChamp = Object.values(donnees)[0];
    if (Array.isArray(premierChamp) && typeof premierChamp[0] === "string") {
      return premierChamp[0];
    }
  }
  return "Une erreur est survenue. Veuillez réessayer.";
}

export default function EcranConnexion({ jetonInvitation }) {
  const naviguer = useNavigate();
  const [telephone, setTelephone] = useState("+237");
  const [code, setCode] = useState("");
  const [codeEnvoye, setCodeEnvoye] = useState(false);
  const [consentementAccepte, setConsentementAccepte] = useState(false);
  const [chargement, setChargement] = useState(false);
  const [erreur, setErreur] = useState("");
  const [confirmation, setConfirmation] = useState("");

  async function traiterFormulaire(evenement) {
    evenement.preventDefault();
    setErreur("");
    setConfirmation("");
    setChargement(true);

    try {
      if (!codeEnvoye) {
        const { data } = await clientApi.post("/auth/demander-code/", { telephone });
        setCodeEnvoye(true);
        if (data.code_test) {
          setCode(data.code_test);
          setConfirmation(
            "Mode test local : aucun SMS ni WhatsApp n’a été envoyé. Le code de test est prérempli."
          );
        } else {
          setConfirmation(
            "Demande acceptée. Si la démo privée est activée, aucun SMS ni WhatsApp n’est envoyé : le code apparaît dans les journaux Runtime de l’API Render."
          );
        }
        return;
      }

      if (!consentementAccepte) {
        setErreur("Veuillez accepter les conditions pour continuer.");
        return;
      }

      const { data } = await clientApi.post("/auth/verifier-code/", {
        telephone,
        code,
        version_consentement: "v1",
        type_consentement: "conditions_utilisation",
      });
      enregistrerJetons(data.acces, data.rafraichissement);

      if (jetonInvitation) {
        setCodeEnvoye(false);
        try {
          await clientApi.post("/tontines/rejoindre/", { jeton: jetonInvitation });
          naviguer("/tableau-de-bord");
        } catch (erreurAdhesion) {
          setConfirmation("Connexion réussie. Votre compte est maintenant authentifié.");
          setErreur(`Impossible de rejoindre la tontine : ${messageErreur(erreurAdhesion)}`);
        }
      } else {
        naviguer("/tableau-de-bord");
      }
    } catch (erreurRequete) {
      setErreur(messageErreur(erreurRequete));
    } finally {
      setChargement(false);
    }
  }

  return (
    <form onSubmit={traiterFormulaire} className="mt-7 space-y-5">
      <label className="block text-sm font-semibold text-texte" htmlFor="telephone">
        Numéro de téléphone
        <input
          id="telephone"
          name="telephone"
          type="tel"
          autoComplete="tel"
          value={telephone}
          onChange={(evenement) => setTelephone(evenement.target.value)}
          disabled={codeEnvoye || chargement}
          required
          className="mt-2 w-full rounded-xl border border-bordure-claire bg-noir-clair px-4 py-3.5 text-base text-texte outline-none transition placeholder:text-texte-faible focus:border-accent disabled:opacity-60"
          placeholder="+2376XXXXXXXX"
        />
      </label>

      {codeEnvoye && (
        <>
          <label className="block text-sm font-semibold text-texte" htmlFor="code">
            Code de vérification
            <input
              id="code"
              name="code"
              type="text"
              inputMode="numeric"
              autoComplete="one-time-code"
              value={code}
              onChange={(evenement) => setCode(evenement.target.value.replace(/\D/g, "").slice(0, 6))}
              required
              minLength={6}
              maxLength={6}
              className="mt-2 w-full rounded-xl border border-bordure-claire bg-noir-clair px-4 py-3.5 text-lg tracking-[0.35em] text-texte outline-none transition focus:border-accent"
              placeholder="••••••"
            />
          </label>
          <label className="flex items-start gap-3 text-sm leading-6 text-texte-doux">
            <input
              type="checkbox"
              checked={consentementAccepte}
              onChange={(evenement) => setConsentementAccepte(evenement.target.checked)}
              className="mt-1 h-4 w-4 accent-accent"
            />
            <span>
              J’accepte les conditions d’utilisation et le traitement de mes données selon
              la version <b className="text-texte">v1</b>.
            </span>
          </label>
          <button
            type="button"
            onClick={() => {
              setCodeEnvoye(false);
              setCode("");
              setConsentementAccepte(false);
              setErreur("");
              setConfirmation("");
            }}
            className="text-sm font-semibold text-accent hover:underline"
          >
            Modifier le numéro
          </button>
        </>
      )}

      {erreur && (
        <p role="alert" className="rounded-xl border border-danger/40 bg-danger/10 px-4 py-3 text-sm text-red-300">
          {erreur}
        </p>
      )}
      {confirmation && (
        <p role="status" className="rounded-xl border border-succes/40 bg-succes/10 px-4 py-3 text-sm text-green-300">
          {confirmation}
        </p>
      )}

      <button
        type="submit"
        disabled={chargement || (codeEnvoye && (code.length !== 6 || !consentementAccepte))}
        className="w-full rounded-xl bg-gradient-to-br from-accent-clair to-accent px-5 py-3.5 font-extrabold text-noir transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-50"
      >
        {chargement ? "Veuillez patienter…" : codeEnvoye ? "Vérifier le code" : "Recevoir un code"}
      </button>

      <p className="text-center text-xs leading-5 text-texte-faible">
        Le code expire après 5 minutes. Vakoa ne vous demandera jamais votre mot de passe.
      </p>
      <div className="text-center">
        <Link to="/" className="text-sm font-medium text-texte-doux hover:text-accent">
          Retour à l’accueil
        </Link>
      </div>
    </form>
  );
}
