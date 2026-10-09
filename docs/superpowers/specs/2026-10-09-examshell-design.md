# Examshell — design

Simulateur local de l'examshell 42 (Python, Rank 03/04/05), en terminal.

## Objectif

S'entraîner dans des conditions proches du vrai exam : sujet tiré au hasard par niveau, code dans `rendu/`, `grademe`, progression par niveau, chrono. Plus un mode entraînement libre. Les sujets sont ceux de 42exam.net, textes inchangés.

## Périmètre

- v1 : Rank 03 (14 exos), Rank 04 (7), Rank 05 (7) = 28 exos Python.
- Hors périmètre : Rank 02 (C), grader C, TUI plein écran, upload/réseau à l'exécution.
- Dépendances : Python 3 stdlib uniquement, y compris le script de build des sujets (le `data.js` est un littéral JS, extrait et converti en JSON en Python).

## Architecture

```
examshell/
  bin/examshell           # lanceur (appelle python -m examshell)
  examshell/              # package (__main__.py = point d'entrée)
    cli.py                # parsing des commandes
    session.py            # état d'une session d'exam (rank, niveau, chrono, tentatives)
    shell.py              # REPL de session : grademe, status, subject, quit
    subjects.py           # chargement/affichage des sujets
    grader.py             # les 3 couches de correction
    sandbox.py            # exécution en sous-processus avec timeout
    state.py              # ~/.examshell/state.json
  exercises/rankNN/<exo>/
    subject.json          # généré depuis 42exam.net (texte inchangé, 9 langues)
    solution.py           # solution de référence (écrite pour respecter le sujet et ses interdits)
    gen.py                # optionnel : générateur d'entrées pour la couche différentielle
  scripts/build_subjects.py   # télécharge rank0N.42exam.net/js/data.js -> subject.json
  tests/                  # tests du moteur
  rendu/                  # code de l'utilisateur (créé à l'exécution)
```

Chaque unité a un rôle unique : `grader` ne connaît ni la session ni le CLI ; `sandbox` ne connaît que « exécuter ce code avec ce timeout » ; `subjects` ne connaît que le format de `subject.json`.

## Sujets

- Source : `https://rankNN.42exam.net/js/data.js` (public, `robots.txt` permissif). Champs utilisés : `level`, `difficulty`, `name`, `file`, `description{en,fr,…}`, `signature`, `examples[{input,output}]`, `forbidden[]`.
- `build_subjects.py` produit un `subject.json` par exo, sans modifier le texte. Relançable pour mettre à jour.
- Affichage (`subject`) au format 42 : nom, `Allowed files`, signature, description, exemples, fonctions interdites. Langue via `--lang` (défaut `en`, `fr` supporté).
- Usage strictement personnel : les sujets sont l'œuvre d'un site tiers non officiel, non redistribués.

## Commandes

- `examshell` : lance une session d'exam. Choix du rank, puis niveaux dans l'ordre. Chrono 4 h.
- `examshell practice` : mode libre — choisir un exo précis, le retenter, voir la solution après échec ou abandon, priorité aux exos jamais réussis.
- Dans une session : `grademe`, `status` (temps restant, niveau, tentatives), `subject`, `quit`.

## Déroulement d'une session

1. Pour le niveau courant, tirage aléatoire d'un exo non encore réussi.
2. Le sujet est affiché et copié dans `subjects/`.
3. L'utilisateur code dans `rendu/<exo>/<file>.py`.
4. `grademe` lance la correction. Réussite → niveau suivant. Échec → message volontairement vague, retry.
5. Fin : tous les niveaux réussis, ou chrono écoulé, ou `quit`. Note finale affichée et enregistrée.

## Correction (`grademe`)

Trois couches, chaque exécution en sous-processus isolé (`python -I`), timeout 5 s par couche :

1. **Exemples du sujet** : chaque `input` est évalué dans le module de l'utilisateur, comparé à `output`.
2. **Fonctions interdites** : analyse AST du fichier (appels, attributs, imports) selon `forbidden`.
3. **Tests différentiels** (uniquement pour les exos qui ont un `gen.py`) : `gen.py` génère des entrées respectant uniquement ce que le sujet spécifie ; la sortie de l'utilisateur est comparée à celle de `solution.py`. Un comportement non spécifié n'est jamais testé.

Échec en mode examen : indique seulement la couche en échec. En mode entraînement : entrée, sortie attendue et sortie obtenue.

Signature : la fonction doit exister avec le nom exact ; une exception ou un timeout compte comme un échec.

## Persistance

`~/.examshell/state.json` : sessions (rank, date, note, durée), exos réussis/échoués, nombre de tentatives. Fichier corrompu ou absent → recréé sans planter.

## Tests du moteur

- Pour chacun des 28 exos : `solution.py` (écrite pour respecter le sujet, pas copiée du PDF) passe les 3 couches (exemples, interdits, différentiel). Une solution du PDF qui viole une règle de son propre sujet est signalée à l'utilisateur plutôt que corrigée en silence.
- Tests unitaires de `grader` (cas qui passe, qui échoue, interdit détecté, timeout), de `sandbox` (boucle infinie, exception) et de `state` (fichier absent/corrompu).
- Test de bout en bout : une session scriptée sur un exo avec la solution de référence.

## Risques et points ouverts

- Les solutions du PDF sont aplaties sur une ligne dans l'extraction texte, donc non réutilisables telles quelles : les `solution.py` sont réécrites à partir des sujets, le PDF ne sert que de recoupement. Les solutions du PDF peuvent différer du comportement attendu par le sujet sur des cas non spécifiés ; `gen.py` est restreint au spécifié pour l'éviter.
- Le nom de la fonction à tester vient de la signature du sujet, pas du nom du fichier (ex. `py_compress_decompress.py` définit `compress`).
- Le format exact des sujets du vrai examshell n'est pas public ; l'affichage est une approximation fidèle du texte, pas de la mise en page.
