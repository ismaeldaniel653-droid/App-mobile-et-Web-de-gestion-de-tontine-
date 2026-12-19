import axios from "axios";

// 👇 SI VITE_API_URL n'est pas mis sur Vercel, on va quand même sur Render
const urlBrute = import.meta.env.VITE_API_URL || "https://app-mobile-et-web-de-gestion-de-tontine.onrender.com";
const baseApi = urlBrute.replace(/\/+$/, "").endsWith("/api")
  ? urlBrute.replace(/\/+$/, "")
  : urlBrute.replace(/\/+$/, "") + "/api";

const cleJetonAcces = "vakoa_jeton_acces";
const cleJetonRafraichissement = "vakoa_jeton_rafraichissement";
const clientApi = axios.create({
  baseURL: baseApi,
  headers: { "Content-Type": "application/json" },
});

function enregistrerJetons(acces, rafraichissement) {
  const ancienRafraichissement = localStorage.getItem(cleJetonRafraichissement);
  if (rafraichissement && ancienRafraichissement && ancienRafraichissement !== rafraichissement) {
    navigator.serviceWorker?.controller?.postMessage({ type: "EFFACER_CACHE_API" });
  }
  if (acces) {
    localStorage.setItem(cleJetonAcces, acces);
  }
  if (rafraichissement) {
    localStorage.setItem(cleJetonRafraichissement, rafraichissement);
  }
}

function effacerJetons() {
  localStorage.removeItem(cleJetonAcces);
  localStorage.removeItem(cleJetonRafraichissement);
  navigator.serviceWorker?.controller?.postMessage({ type: "EFFACER_CACHE_API" });
}

function redirigerVersConnexion() {
  effacerJetons();
  if (window.location.pathname !== "/connexion") {
    window.location.assign("/connexion");
  }
}

clientApi.interceptors.request.use((configuration) => {
  const acces = localStorage.getItem(cleJetonAcces);
  if (acces) {
    configuration.headers.Authorization = `Bearer ${acces}`;
  }
  return configuration;
});

let rafraichissementEnCours;

clientApi.interceptors.response.use(
  (reponse) => reponse,
  async (erreur) => {
    const configuration = erreur.config;
    if (erreur.response?.status !== 401 || !configuration || configuration._rejoue) {
      return Promise.reject(erreur);
    }

    configuration._rejoue = true;
    const jetonRafraichissement = localStorage.getItem(cleJetonRafraichissement);
    if (!jetonRafraichissement) {
      redirigerVersConnexion();
      return Promise.reject(erreur);
    }

    try {
      if (!rafraichissementEnCours) {
        rafraichissementEnCours = axios
          .post(`${baseApi}/auth/rafraichir/`, { refresh: jetonRafraichissement })
          .then(({ data }) => {
            const acces = data.acces || data.access;
            const rafraichissement = data.rafraichissement || data.refresh;
            if (!acces) {
              throw new Error("La reponse de rafraichissement ne contient pas de jeton acces.");
            }
            enregistrerJetons(acces, rafraichissement);
            return acces;
          })
          .finally(() => {
            rafraichissementEnCours = undefined;
          });
      }

      const acces = await rafraichissementEnCours;
      configuration.headers = configuration.headers || {};
      configuration.headers.Authorization = `Bearer ${acces}`;
      return clientApi(configuration);
    } catch (erreurRafraichissement) {
      redirigerVersConnexion();
      return Promise.reject(erreurRafraichissement);
    }
  },
);

export { clientApi, enregistrerJetons, effacerJetons };
