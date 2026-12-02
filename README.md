# Pomodoro

Un minuteur Pomodoro pour Windows et Linux, simple et configurable, pour réviser ou travailler sans se disperser.

## Fonctionnalités

- Cercle de progression, heure de fin affichée, temps restant dans la barre des tâches
- Champ « Sur quoi je travaille maintenant ? » pour garder un objectif unique
- Parking à pensées : noter une idée parasite pour l'oublier et y revenir en pause
- Objectif quotidien avec barre de progression et temps total travaillé
- Bouton +5 min pour ne pas casser le flow, bouton Passer, Reset, raccourci Espace
- Préréglages (Classique 25/5, Démarrage doux 10/3, Court 15/5, Deep work 50/10)
- Durées, nombre de cycles, objectif, volume du son, enchaînement automatique et premier plan réglables
- Astuces à chaque phase (eau, étirements, respiration)

## Utilisation

### Windows

Télécharger `Pomodoro.exe` dans la page Releases et le lancer. Aucune installation.

Windows peut afficher un avertissement car l'exécutable n'est pas signé : « Informations complémentaires » puis « Exécuter quand même ».

### Linux (Debian, Ubuntu, Linux Mint…)

```
sudo apt install python3-tk python3-venv alsa-utils
git clone https://github.com/Cowboy9110/Pomodoro.git
cd Pomodoro
python3 -m venv .venv
.venv/bin/pip install customtkinter pillow
.venv/bin/python pomodoro.py
```

Le son passe par `aplay` (paquet `alsa-utils`).

## Confidentialité

L'application n'utilise pas le réseau. Ses données (réglages, statistiques, pensées) sont stockées uniquement dans `%APPDATA%\Pomodoro\data.json` sous Windows, et dans `~/.local/share/Pomodoro/data.json` sous Linux.

## Lancer depuis les sources

```
pip install customtkinter
python pomodoro.py
```

## Construire l'exécutable

La même commande fonctionne sous Windows et sous Linux (PyInstaller 6 ou plus récent). Chaque système produit son propre exécutable : `dist\Pomodoro.exe` sous Windows, `dist/Pomodoro` sous Linux.

```
pip install pyinstaller customtkinter pillow
python make_icon.py
pyinstaller --noconfirm --onefile --noconsole --name Pomodoro --icon icon.ico --add-data "icon.ico:." --collect-all customtkinter pomodoro.py
```

Sous Linux, l'exécutable a aussi besoin du son via `aplay` (paquet `alsa-utils`).

## Licence

MIT
