# examshell

Simulateur d'examshell 42 en terminal, en Python (Rank 03 / 04 / 05).
Bibliothèque standard uniquement, aucune dépendance à installer.

## Prérequis

- Python 3.10 ou plus récent

## Utilisation

    bin/examshell              # session d'examen (chrono 4 h)
    bin/examshell practice     # mode entraînement
    bin/examshell list         # liste des exercices par rank et niveau

Options :

- `--rank 03|04|05` : rank à passer (demandé au lancement si absent)
- `--lang en|fr` : langue des sujets (défaut : `en`)
- `--workdir DIR` : dossier de travail contenant `subjects/<exo>.txt` (sujet) et `rendu/` (défaut : dossier courant)
- `--seed N` : graine du tirage, pour rejouer le même tirage

En mode `practice`, on peut aussi viser un exercice précis : `bin/examshell practice <exo>`.

## Où écrire ton code

Dans le dossier de travail, à l'emplacement `rendu/<exo>/<fichier>`
(le nom du fichier est indiqué dans le sujet), par exemple `rendu/<exo>/<exo>.py`.

## Commandes en session

- `subject` : réaffiche le sujet
- `grademe` : lance la correction
- `status` : état de la session (niveau, temps restant)
- `quit` : quitte (Ctrl-C ne termine pas l'examen : il revient à l'invite ; Ctrl-D termine la session)

En examen, la commande cachée `cheat` active/désactive le mode cheat ;
il débloque `nocd`, qui supprime le cooldown de `grademe`.

En `practice`, trois commandes de plus :

- `hint` : indice progressif, un niveau de plus à chaque appel (approche
  → cas limites → squelette du code sans les expressions), sans jamais
  révéler la solution complète ;
- `solution` : affiche la solution de référence ;
- `skip` : abandonne l'exercice sans le valider.

Des indices écrits à la main peuvent être ajoutés dans `subject.json`
(`"hints": ["..."]` ou `{"fr": [...], "en": [...]}`), affichés avant les
indices générés.

## Comment fonctionne la correction

- les exemples du sujet sont exécutés et comparés au résultat attendu ;
- les constructions interdites par le sujet sont détectées et refusées ;
- ton code est comparé à la solution de référence sur des entrées générées
  (test différentiel), dans un sous-processus avec limite de temps.

## Sujets

Les sujets proviennent de 42exam.net, un site non officiel. Les fichiers
`solution.py` sont les solutions de référence de ce dépôt. Pour régénérer
les sujets :

    python3 scripts/build_subjects.py

## Tests

    python3 -m unittest discover -s tests -t .
