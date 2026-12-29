/**
 * Client minimal pour l'API WMaker.
 *
 * Authentification : api_sig = md5(WM_API_SECRET + WM_API_KEY + method)
 *
 * Variables d'environnement (voir .envrc.example, chargées par direnv) :
 *   WM_API_URL              (optionnel) défaut : https://www.wegofunk.com/api/
 *   WM_API_KEY              (requis)
 *   WM_API_SIG_<METHODE>    signature pré-calculée d'une méthode,
 *                           ex. WM_API_SIG_POST_GETALL pour post.getAll
 *   WM_API_SECRET           pour calculer la signature des autres méthodes
 */

import { createHash } from "node:crypto";

const API_URL = process.env.WM_API_URL || "https://www.wegofunk.com/api/";
const API_KEY = process.env.WM_API_KEY;
const API_SECRET = process.env.WM_API_SECRET;

if (!API_KEY) {
  throw new Error("WM_API_KEY manquant : copier .envrc.example vers .envrc puis `direnv allow`.");
}

export function sigEnvName(method) {
  return `WM_API_SIG_${method.replace(/\./g, "_").toUpperCase()}`;
}

function getSig(method) {
  const known = process.env[sigEnvName(method)];
  if (known) return known;
  if (!API_SECRET) {
    throw new Error(
      `Aucune signature pour "${method}". Définir ${sigEnvName(method)} ou WM_API_SECRET.`
    );
  }
  return createHash("md5")
    .update(API_SECRET + API_KEY + method)
    .digest("hex");
}

export async function callApi(method, params = {}) {
  const url = new URL(API_URL);
  url.searchParams.set("api_key", API_KEY);
  url.searchParams.set("api_sig", getSig(method));
  url.searchParams.set("method", method);
  url.searchParams.set("format", "json");
  for (const [k, v] of Object.entries(params)) {
    url.searchParams.set(k, String(v));
  }

  const res = await fetch(url.toString());
  if (!res.ok) {
    throw new Error(`API ${method} → HTTP ${res.status}`);
  }
  return res.json();
}
