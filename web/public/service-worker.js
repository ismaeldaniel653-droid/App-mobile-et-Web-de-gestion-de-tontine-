const CACHE_API = "vakoa-api-v1";
const CACHE_STATIC = "vakoa-static-v1";
const MAX_API_ENTRIES = 50;
const MAX_STATIC_ENTRIES = 100;

self.addEventListener("install", (event) => {
  event.waitUntil(self.skipWaiting());
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    (async () => {
      const currentCaches = new Set([CACHE_API, CACHE_STATIC]);
      const cacheNames = await caches.keys();
      await Promise.all(
        cacheNames
          .filter((name) => name.startsWith("vakoa-") && !currentCaches.has(name))
          .map((name) => caches.delete(name)),
      );
      await self.clients.claim();
    })(),
  );
});

self.addEventListener("message", (event) => {
  if (event.data?.type === "EFFACER_CACHE_API") {
    event.waitUntil(caches.delete(CACHE_API));
  }
});

self.addEventListener("fetch", (event) => {
  const request = event.request;
  if (request.method !== "GET") return;

  const url = new URL(request.url);
  if (url.origin !== self.location.origin) return;

  if (estRouteTontineHorsLigne(url.pathname)) {
    event.respondWith(reseauPuisCacheApi(request));
    return;
  }

  if (request.mode === "navigate" || estRessourceStatique(url.pathname)) {
    event.respondWith(reseauPuisCacheStatique(request));
  }
});

function estRouteTontineHorsLigne(pathname) {
  const path = pathname.replace(/\/+$/, "");
  return path === "/api/tontines" || /^\/api\/tontines\/\d+$/.test(path);
}

function estRessourceStatique(pathname) {
  return (
    pathname.startsWith("/assets/") ||
    pathname.startsWith("/icons/") ||
    pathname === "/manifest.webmanifest" ||
    pathname === "/favicon.ico"
  );
}

async function creerCleCacheApi(request) {
  const authorization = request.headers.get("Authorization");
  if (!authorization || !self.crypto?.subtle) return null;

  const digest = await self.crypto.subtle.digest(
    "SHA-256",
    new TextEncoder().encode(authorization),
  );
  const empreinte = Array.from(new Uint8Array(digest))
    .map((octet) => octet.toString(16).padStart(2, "0"))
    .join("");
  const cacheUrl = new URL(request.url);
  cacheUrl.searchParams.set("__vakoa_partition", empreinte);
  const headers = new Headers(request.headers);
  headers.delete("Authorization");
  headers.delete("Cookie");
  return new Request(cacheUrl, { method: "GET", headers });
}

async function reseauPuisCacheApi(request) {
  let cacheKey = null;
  try {
    cacheKey = await creerCleCacheApi(request);
  } catch (erreur) {
    console.error("Impossible de préparer la clé du cache API Vakoa.", erreur);
  }

  try {
    const response = await fetch(request);
    const contentType = response.headers.get("Content-Type") || "";
    const cacheControl = response.headers.get("Cache-Control") || "";
    if (
      cacheKey &&
      response.status === 200 &&
      contentType.includes("application/json") &&
      !/no-store/i.test(cacheControl)
    ) {
      try {
        const cache = await caches.open(CACHE_API);
        await cache.put(cacheKey, response.clone());
        await limiterEntrees(cache, MAX_API_ENTRIES);
      } catch (erreur) {
        console.error("Impossible d’enregistrer la réponse API dans le cache Vakoa.", erreur);
      }
    }
    return response;
  } catch (erreurReseau) {
    if (cacheKey) {
      try {
        const cache = await caches.open(CACHE_API);
        const cachedResponse = await cache.match(cacheKey);
        if (cachedResponse) return cachedResponse;
      } catch (erreurCache) {
        console.error("Impossible de lire le cache API Vakoa.", erreurCache);
      }
    }
    throw erreurReseau;
  }
}

async function reseauPuisCacheStatique(request) {
  const cache = await caches.open(CACHE_STATIC);
  try {
    const response = await fetch(request);
    if (response.ok && !/no-store/i.test(response.headers.get("Cache-Control") || "")) {
      try {
        await cache.put(request, response.clone());
        await limiterEntrees(cache, MAX_STATIC_ENTRIES);
      } catch (erreur) {
        console.error("Impossible d’enregistrer une ressource Vakoa dans le cache.", erreur);
      }
    }
    return response;
  } catch (erreurReseau) {
    const cachedResponse = await cache.match(request);
    if (cachedResponse) return cachedResponse;

    if (request.mode === "navigate") {
      const shell = await cache.match(new URL("/", self.location.origin).href);
      if (shell) return shell;
      return new Response("Vakoa est indisponible hors connexion.", {
        status: 503,
        headers: { "Content-Type": "text/plain; charset=utf-8", "Cache-Control": "no-store" },
      });
    }
    throw erreurReseau;
  }
}

async function limiterEntrees(cache, maximum) {
  const keys = await cache.keys();
  const excedent = keys.length - maximum;
  if (excedent > 0) {
    await Promise.all(keys.slice(0, excedent).map((key) => cache.delete(key)));
  }
}
