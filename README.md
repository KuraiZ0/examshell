# examshell

Simulateur d'examshell 42 (Python, Rank 03 / 04 / 05) en terminal.

    bin/examshell              # session d'examen (chrono 4 h)
    bin/examshell practice     # mode entraînement
    bin/examshell list         # liste des exos

Dans une session : `subject`, `grademe`, `status`, `quit`.
Ton code va dans `rendu/<exo>/<exo>.py`. Tests : `python3 -m unittest discover -s tests -t .`
