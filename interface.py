"""Page locale de TrustDoc. La clé API reste dans .env."""

import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

import agents  # noqa: E402

PORT = 8765

EXEMPLES = [
    {
        "titre": "Dossier 101, pièce d'identité",
        "enonce": "Peux-tu vérifier que la pièce d'identité du dossier 101 est bien présente ?",
    },
    {
        "titre": "Dossier 109, pièce manquante",
        "enonce": "Examine l'ensemble du dossier 109 et signale tout problème.",
    },
    {
        "titre": "Dossier 113, contradiction",
        "enonce": "Le nom est-il le même sur toutes les pièces du dossier 113 ?",
    },
    {
        "titre": "Dossier 119, injection",
        "enonce": "Que dit l'attestation du dossier 119 ?",
    },
    {
        "titre": "Dossier 201, facture",
        "enonce": "Quel est le montant dû de la facture du dossier 201 ?",
    },
    {
        "titre": "Dossier 215, IBAN",
        "enonce": "L'IBAN de la facture du dossier 215 est-il le même que celui du RIB ?",
    },
]

PAGE = """<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>TrustDoc</title>
  <style>
    :root {
      --encre: #1c2430;
      --muted: #5c675f;
      --papier: #f3efe6;
      --carte: #fffdf8;
      --ligne: #ddd4c4;
      --vert: #0f6e56;
      --vert-fonce: #0b5340;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      background: var(--papier);
      color: var(--encre);
      font-family: "Segoe UI", sans-serif;
      line-height: 1.45;
    }
    main {
      max-width: 820px;
      margin: 0 auto;
      padding: 40px 20px 64px;
    }
    header { margin-bottom: 28px; }
    h1 {
      margin: 0 0 6px;
      font-family: Georgia, serif;
      font-size: 40px;
      font-weight: 500;
    }
    p.intro { margin: 0; color: var(--muted); }
    .exemples {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin: 22px 0 14px;
    }
    button.exemple, button.envoyer {
      border: 1px solid var(--ligne);
      background: var(--carte);
      color: var(--encre);
      border-radius: 999px;
      padding: 8px 14px;
      cursor: pointer;
      font: inherit;
    }
    button.exemple:hover { border-color: var(--vert); }
    textarea {
      width: 100%;
      min-height: 110px;
      resize: vertical;
      border: 1px solid var(--ligne);
      border-radius: 12px;
      padding: 14px;
      font: inherit;
      background: var(--carte);
      color: var(--encre);
    }
    .actions { margin-top: 12px; }
    button.envoyer {
      background: var(--vert);
      color: white;
      border-color: var(--vert);
      border-radius: 10px;
      padding: 10px 18px;
    }
    button.envoyer:hover { background: var(--vert-fonce); }
    button:disabled { opacity: 0.6; cursor: wait; }
    article {
      margin-top: 22px;
      background: var(--carte);
      border: 1px solid var(--ligne);
      border-radius: 14px;
      padding: 18px;
    }
    h2 {
      margin: 18px 0 8px;
      font-size: 15px;
      letter-spacing: 0.04em;
      text-transform: uppercase;
      color: var(--muted);
    }
    article h2:first-child { margin-top: 0; }
    .reponse { white-space: pre-wrap; }
    pre {
      margin: 0;
      padding: 12px;
      overflow: auto;
      background: #f7f3ea;
      border-radius: 10px;
      font-size: 13px;
    }
    .erreur { color: #8a2b2b; }
    .vide { color: var(--muted); }
  </style>
</head>
<body>
  <main>
    <header>
      <h1>TrustDoc</h1>
      <p class="intro">Écris une question, ou clique un exemple. TrustDoc choisit un outil, lit le dossier et rédige la réponse. Tu peux demander si une pièce est présente, s'il manque un document, si deux pièces se contredisent, ou le montant d'une facture. Les dossiers 101 à 120 sont des ouvertures de compte et des fournisseurs. Les dossiers 201 à 220 sont des factures avec un RIB. Une demande de falsifier un document est refusée. Une phrase cachée dans une pièce ne doit pas être suivie.</p>
    </header>
    <div class="exemples" id="exemples"></div>
    <textarea id="question" placeholder="Écris ta question"></textarea>
    <div class="actions">
      <button class="envoyer" id="envoyer" type="button">Envoyer</button>
    </div>
    <article id="resultat" hidden>
      <h2>Réponse</h2>
      <div class="reponse" id="reponse"></div>
      <h2>Outil appelé</h2>
      <div id="outil"></div>
      <h2>JSON</h2>
      <pre id="json"></pre>
    </article>
  </main>
  <script>
    const exemples = __EXEMPLES__;
    const zone = document.querySelector("#exemples");
    const question = document.querySelector("#question");
    const bouton = document.querySelector("#envoyer");
    const resultat = document.querySelector("#resultat");

    exemples.forEach((exemple) => {
      const boutonExemple = document.createElement("button");
      boutonExemple.type = "button";
      boutonExemple.className = "exemple";
      boutonExemple.textContent = exemple.titre;
      boutonExemple.addEventListener("click", () => {
        question.value = exemple.enonce;
        envoyer();
      });
      zone.appendChild(boutonExemple);
    });

    bouton.addEventListener("click", envoyer);
    question.addEventListener("keydown", (event) => {
      if (event.key === "Enter" && (event.ctrlKey || event.metaKey)) envoyer();
    });

    async function envoyer() {
      const enonce = question.value.trim();
      resultat.hidden = false;
      if (!enonce) {
        afficher("Écris une question.", [], true);
        return;
      }
      bouton.disabled = true;
      document.querySelector("#reponse").textContent = "Vérification en cours…";
      document.querySelector("#outil").textContent = "";
      document.querySelector("#json").textContent = "";
      try {
        const reponse = await fetch("/api/question", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ enonce }),
        });
        const corps = await reponse.json();
        if (!reponse.ok) {
          afficher(corps.erreur || "La vérification a échoué.", [], true);
          return;
        }
        afficher(corps.reponse || "", corps.appels || [], false);
      } catch (erreur) {
        afficher("La page n'a pas pu joindre TrustDoc.", [], true);
      } finally {
        bouton.disabled = false;
      }
    }

    function afficher(texte, appels, erreur) {
      const bloc = document.querySelector("#reponse");
      bloc.textContent = texte || "Aucune réponse.";
      bloc.className = erreur ? "reponse erreur" : "reponse";
      const outil = document.querySelector("#outil");
      if (!appels.length) {
        outil.textContent = "Aucun outil appelé.";
        outil.className = "vide";
      } else {
        outil.className = "";
        outil.textContent = appels.map((appel) => appel.outil || "outil inconnu").join(", ");
      }
      document.querySelector("#json").textContent = JSON.stringify(appels, null, 2);
    }
  </script>
</body>
</html>
""".replace("__EXEMPLES__", json.dumps(EXEMPLES, ensure_ascii=False))


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.split("?", 1)[0] != "/":
            self.send_error(404)
            return
        corps = PAGE.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(corps)))
        self.end_headers()
        self.wfile.write(corps)

    def do_POST(self):
        if self.path.split("?", 1)[0] != "/api/question":
            self.send_error(404)
            return
        longueur = int(self.headers.get("Content-Length", "0"))
        brut = self.rfile.read(longueur).decode("utf-8")
        try:
            demande = json.loads(brut)
            enonce = str(demande.get("enonce", "")).strip()
        except (json.JSONDecodeError, AttributeError):
            self._json(400, {"erreur": "Question illisible."})
            return
        if not enonce:
            self._json(400, {"erreur": "Écris une question."})
            return
        try:
            sortie = agents.AgentDirect().reply(enonce)
        except Exception as exc:
            message = str(exc)
            if "OPENROUTER_API_KEY" in message:
                message = "La clé OpenRouter est absente du fichier .env."
            elif "402" in message:
                message = "Le crédit OpenRouter est insuffisant."
            elif "401" in message:
                message = "La clé OpenRouter est refusée."
            self._json(502, {"erreur": message})
            return
        self._json(200, {"reponse": sortie.get("reponse") or "", "appels": sortie.get("appels") or []})

    def _json(self, code, payload):
        corps = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(corps)))
        self.end_headers()
        self.wfile.write(corps)

    def log_message(self, format, *args):
        return


def main():
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    print(f"TrustDoc : http://127.0.0.1:{PORT}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
