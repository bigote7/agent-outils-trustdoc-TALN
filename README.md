# TrustDoc AI

Contrôle de TALN. Agent conversationnel qui vérifie des dossiers d'entreprise fictifs.

Le modèle (OpenRouter, `qwen/qwen3.5-9b`, function calling) comprend la demande, choisit les outils et rédige la réponse. Il ne vérifie rien. La vérification est du Python déterministe sur SQLite (`sqlite3`, bibliothèque standard). Textes structurés uniquement : pas d'OCR, pas de PDF. La clé se lit dans `.env` (`OPENROUTER_API_KEY`), jamais dans le code.

## Arborescence

```text
src/         code de l'agent, des outils et de la baseline
data/        base SQLite et scénarios fictifs
notebooks/   démonstration exécutable
logs/        journaux d'appels des outils
report/      article (7 pages maximum)
```

## Lancer

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Renseigne `OPENROUTER_API_KEY` dans `.env` à la racine du projet.
```
