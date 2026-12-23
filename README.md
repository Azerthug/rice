<p align="center">
  <img src="docs/banner.svg" alt="bubblegum — rice Hyprland pour Framework Laptop 12" width="100%">
</p>

<p align="center">
  <b>Un bureau Hyprland doux et discret, pensé pour un convertible.</b><br>
  Rien à l'écran au repos · des couleurs qui suivent le fond d'écran · un mode tablette qui se lance tout seul
</p>

<p align="center">
  <a href="#-installation">Installation</a> ·
  <a href="#-raccourcis">Raccourcis</a> ·
  <a href="#-mode-tablette">Tablette</a> ·
  <a href="#-fonds-décran-et-thèmes">Fonds d'écran</a> ·
  <a href="#-un-fond-qui-bat-à-ton-rythme">Pouls</a> ·
  <a href="#-dépannage">Dépannage</a>
</p>

---

## ✨ En bref

| | |
|---|---|
| 🫧 **Barre invisible** | Aucune barre au repos. La grille d'espaces apparaît un instant quand tu changes d'espace, la barre entière quand tu touches le haut de l'écran. |
| 🎨 **Thème vivant** | Les couleurs viennent du fond d'écran (*Auto*) ou de la palette fixe *Bubblegum*, assortie au Framework 12 rose. Tout suit : barre, terminal, lanceur, notifications, verrouillage, clavier virtuel. |
| 🫧 **Transition en bulle** | Le nouveau fond s'ouvre comme une bulle de savon, à partir du curseur. |
| 📱 **Mode tablette** | Écran replié : gestes tactiles, clavier en îlots posé sur les fenêtres, rotation auto, stylet. |
| 💓 **Fond qui bat** | *SKIPPED A BEAT* bat au rythme de ton pouls, lu sur une montre Withings. |
| 🔀 **GNOME à portée** | Un raccourci pour passer de Hyprland à GNOME, et inversement. |

### La palette Bubblegum

<p align="center"><img src="docs/palette.svg" alt="Palette Bubblegum" width="100%"></p>

### Ce qui tourne dessous

| Rôle | Outil |
|---|---|
| Gestionnaire de fenêtres | [Hyprland](https://hyprland.org) (config en **Lua**) |
| Barre | Waybar (deux barres : `mini` et `full`) |
| Lanceur · menus | rofi · fuzzel |
| Terminal | kitty |
| Notifications | mako |
| Verrouillage · veille | hyprlock · hypridle |
| Fonds d'écran | hyprpaper (images) · mpvpaper (vidéos) |
| Couleurs auto | matugen |
| Fichiers | Nautilus, aux couleurs du thème |
| Clavier virtuel | squeekboard |
| Bluetooth | bluez · blueman |
| Panneau rapide | python-gobject · gtk3 · gtk-layer-shell (déjà requis par le mode tablette) |

---

## 📦 Installation

Sur Arch Linux, avec un compte qui peut utiliser `sudo` :

```bash
git clone https://github.com/Azerthug/rice.git ~/dotfiles
cd ~/dotfiles && bash install.sh
```

Le script :

1. installe les paquets avec `pacman` ;
2. relie `~/.config/{hypr,waybar,kitty,fuzzel,mako,rofi}` à ce dossier par des **liens symboliques**. Modifier l'un modifie l'autre. Les configs déjà présentes sont gardées en `*.bak-DATE` ;
3. active le Bluetooth, met les applis GTK en sombre et applique le thème Bubblegum.

Ensuite, à faire à la main :

```bash
yay -S mpvpaper                          # fonds animés (AUR)
sudo pacman -S rnote                     # notes au stylet (facultatif)
flatpak install flathub org.localsend.localsend_app   # partage de fichiers (SUPER + S)
bash ~/dotfiles/hypr/wallpapers/build.sh # les six fonds créés par code
bash ~/dotfiles/hypr/goldfish/build.sh   # GOLDFISH
bash ~/dotfiles/hypr/skipped/build.sh    # SKIPPED A BEAT
bash ~/dotfiles/hypr/axolotl/build.sh    # AXOLOTLS
bash ~/dotfiles/hypr/expo/build.sh       # vue d'ensemble (SUPER deux fois)
```

Déconnecte-toi, puis choisis **Hyprland** dans GDM. Le navigateur Zen (Flatpak `app.zen_browser.zen`) s'installe à part.

> [!TIP]
> Ne lance jamais `yay` avec `sudo` : il demande lui-même le mot de passe quand il en a besoin.

---

## ⌨️ Raccourcis

`SUPER` = la touche Windows.

### Applis

| Raccourci | Action |
|---|---|
| <kbd>SUPER</kbd> + <kbd>Entrée</kbd> | Terminal |
| <kbd>SUPER</kbd> + <kbd>Espace</kbd> | Lanceur (rofi : icônes aux couleurs du thème, à droite) |
| <kbd>SUPER</kbd> + <kbd>E</kbd> / <kbd>B</kbd> | Fichiers / Navigateur |
| <kbd>SUPER</kbd> + <kbd>S</kbd> | LocalSend : envoyer des fichiers au téléphone ou à un autre PC |
| <kbd>SUPER</kbd> + <kbd>W</kbd> | Fonds d'écran et thèmes |
| <kbd>SUPER</kbd> + <kbd>Maj</kbd> + <kbd>V</kbd> | Historique du presse-papiers |
| <kbd>SUPER</kbd> + <kbd>L</kbd> | Verrouiller |
| <kbd>SUPER</kbd> + <kbd>Échap</kbd> | Menu d'alimentation |

### Fenêtres

| Raccourci | Action |
|---|---|
| <kbd>SUPER</kbd> + <kbd>Q</kbd> | Fermer |
| <kbd>SUPER</kbd> + <kbd>F</kbd> / <kbd>V</kbd> | Plein écran / Flottante |
| *(automatique)* | Une fenêtre seule dans son espace occupe tout l'écran, bord à bord ; dès la deuxième, retour aux tuiles |
| <kbd>SUPER</kbd> + <kbd>J</kbd> / <kbd>P</kbd> | Inverser la découpe / Pseudo-tiling |
| <kbd>SUPER</kbd> + <kbd>Alt</kbd> + flèches | Changer de fenêtre dans l'espace |
| <kbd>SUPER</kbd> + <kbd>Ctrl</kbd> + flèches | Changer de fenêtre (avec <kbd>Maj</kbd> : la déplacer) |
| <kbd>SUPER</kbd> + clic gauche / droit | Déplacer / Redimensionner à la souris |

### Espaces de travail

Les espaces forment une **grille 3 × 3** :

```
 1 │ 2 │ 3
───┼───┼───
 4 │ 5 │ 6
───┼───┼───
 7 │ 8 │ 9
```

| Raccourci | Action |
|---|---|
| <kbd>SUPER</kbd> + flèches | Se déplacer dans la grille (avec <kbd>Maj</kbd> : y emmener la fenêtre) |
| <kbd>SUPER</kbd> + <kbd>1</kbd>…<kbd>9</kbd> | Aller à un espace (avec <kbd>Maj</kbd> : y envoyer la fenêtre) |
| <kbd>SUPER</kbd> deux fois | Vue d'ensemble des 9 espaces (clic ou flèches + Entrée pour choisir, Échap pour fermer) |
| <kbd>SUPER</kbd> + molette | Espace suivant / précédent |
| 3 doigts sur le pavé tactile | Changer d'espace |

Les chiffres utilisent les codes de touches : sur un clavier AZERTY, pas besoin de <kbd>Maj</kbd>.

### Système

| Raccourci | Action |
|---|---|
| <kbd>SUPER</kbd> + <kbd>T</kbd> | Mode tablette (forcer / quitter) |
| <kbd>SUPER</kbd> + <kbd>K</kbd> | Clavier virtuel |
| <kbd>SUPER</kbd> + <kbd>R</kbd> | Verrouiller la rotation |
| <kbd>SUPER</kbd> + <kbd>Maj</kbd> + <kbd>B</kbd> | Épingler / désépingler la barre |
| <kbd>SUPER</kbd> + <kbd>Maj</kbd> + <kbd>G</kbd> | Passer sur GNOME |
| Bouton d'alimentation | Un appui : menu d'alimentation · deux appuis : redémarrer · appui long : éteindre (voir plus bas) |
| <kbd>SUPER</kbd> + <kbd>Maj</kbd> + <kbd>S</kbd> | Capture : on sélectionne une zone tout de suite. Une fine barre au bord gauche de l'écran se déplie au survol (ou au doigt) : photo ou vidéo, zone, fenêtre (on clique dessus) ou écran entier. Photos copiées et rangées dans `~/Images`, vidéos dans `~/Videos` (il faut `wf-recorder`). Pendant une vidéo, le même raccourci l'arrête. Échap annule |
| <kbd>Impr</kbd> | Capture d'une zone, copiée dans le presse-papiers |
| <kbd>Maj</kbd> + <kbd>Impr</kbd> | Capture de l'écran entier dans `~/Images` |
| Touches volume, luminosité, lecture | Elles marchent, même écran verrouillé |

L'appui long demande un petit service à installer une fois. Le script teste d'abord le bouton, et n'installe rien si ça ne marche pas :

```bash
sudo bash ~/dotfiles/hypr/power/install.sh          # « remove » à la fin pour désinstaller
```

---

## 🫧 La barre du haut

Cachée par défaut, elle ne prend **aucune place** à l'écran.

- **Changer d'espace** montre un instant la grille et le nom de la fenêtre.
- **Toucher le bord haut** avec la souris, ou ouvrir le lanceur, montre la barre entière. Elle reste tant que la souris est dessus.
- <kbd>SUPER</kbd> + <kbd>Maj</kbd> + <kbd>B</kbd> la garde affichée.

**Panneau rapide** (`hypr/quick/quick.py`) : un clic sur le son, la luminosité, le Wi-Fi ou le Bluetooth ouvre un panneau aux couleurs du thème, sur le bon onglet. Recliquer, cliquer à côté ou <kbd>Échap</kbd> le ferme. Dans l'onglet son, on choisit la sortie et le micro (haut-parleurs, prise jack, casque Bluetooth ; un casque appairé mais éteint se connecte d'un clic). Le volume appli par appli reste dans les réglages complets (pavucontrol).

| Onglet | Ce qu'il fait |
|---|---|
| 󰕾 Son | Volume et micro (clic sur l'icône : couper), choix de la sortie et de l'entrée (haut-parleurs, casque…) |
| 󰃠 Luminosité | Curseur (jamais sous 3 %, pour ne pas avoir un écran noir) ; la molette sur l'icône marche toujours |
| 󰤨 Wi-Fi | Allumer/couper, réseaux autour (bande 2,4 ou 5 GHz), connexion en un clic ; le mot de passe est demandé dans le panneau |
| 󰂯 Bluetooth | Allumer/couper, connecter ou déconnecter, batterie, recherche et appairage de nouveaux appareils |

« Réglages complets », en bas du panneau, ouvre l'appli classique. Au clic droit sur l'icône : pavucontrol (son), nm-connection-editor (Wi-Fi), allumer/éteindre (Bluetooth) ; clic molette sur le Bluetooth : blueman.

---

## 📱 Mode tablette

Il s'active tout seul quand l'écran est replié et se coupe quand on le déplie.

| Geste | Action |
|---|---|
| Glisser depuis le **haut** | Panneau : volume, luminosité, lecture, Bluetooth, outils |
| Glisser depuis le **bas** | Quitter le plein écran, sinon ouvrir les applis |
| Glisser depuis la **gauche / droite** | Changer d'espace |

- **Une fenêtre à la fois.** La barre du bas donne accès aux applis, aux fenêtres, aux espaces et au clavier.
- **Rotation** : l'écran, le tactile et le stylet tournent ensemble. La rotation se verrouille depuis le panneau.
- **Stylet** : l'icône stylet coupe le tactile pour que la paume ne gêne pas. Touche-la avec le stylet pour le réactiver, ou d'un petit appui du doigt après avoir lancé une fois `sudo bash ~/dotfiles/hypr/tablet/tactile-install.sh`.
- **Clavier** : des touches en îlots, posées **par-dessus** les fenêtres sans les écraser. Il marche aussi sur l'écran de verrouillage.
- **Notes** : si `rnote` ou `xournalpp` est installé, un bouton Notes apparaît.

---

## 🎨 Fonds d'écran et thèmes

<kbd>SUPER</kbd> + <kbd>W</kbd> ouvre le menu. Il a trois onglets ; <kbd>Maj</kbd> + <kbd>←</kbd>/<kbd>→</kbd> passe de l'un à l'autre.

| Onglet | Contenu |
|---|---|
| **Statique** | les images de `~/Pictures/Wallpapers/static` |
| **Animé** | les vidéos de `~/Pictures/Wallpapers/animated` (il faut `mpvpaper`) |
| **Thème** | *Auto* (couleurs prises dans le fond) ou *Bubblegum* (palette fixe) |

Pour ajouter un fond, il suffit de déposer le fichier dans le bon dossier.

### L'explorateur de fichiers

Fichiers (Nautilus) suit le thème : fond translucide et flouté, barre latérale en pilules, dossiers à la couleur du moment. Le style se règle dans `gtk/style.css` ; relance ensuite `theme.sh apply`. Une fenêtre déjà ouverte garde ses anciennes couleurs jusqu'à sa réouverture.

Le lanceur (<kbd>SUPER</kbd> + <kbd>Espace</kbd>, `rofi/launcher.rasi`) affiche chaque appli avec son icône **tout à droite**, recolorée aux couleurs du thème : `hypr/scripts/app-icons.py` passe les icônes habituelles en dégradé (sombre → couleur *overlay*, clair → accent) et les range dans un thème d'icônes à part, `Rice-apps`, que seul le lanceur utilise. `theme.sh` le relance à chaque changement de couleurs. Après l'installation d'une nouvelle appli, lance `~/dotfiles/hypr/scripts/app-icons.py` pour qu'elle ait aussi son icône recolorée (sinon elle garde l'originale). Pour des icônes plus contrastées, change `overlay` en `surface` dans ce script.

Les couleurs s'appliquent aussi aux autres applis GNOME récentes, y compris dans la session GNOME. Pour revenir au style d'origine, supprime le lien `~/.config/gtk-4.0/gtk.css`, puis `gsettings reset org.gnome.desktop.interface icon-theme`.

### Le navigateur Zen

L'interface et les pages internes de Zen (réglages, nouvel onglet) prennent aussi les couleurs du thème, **à son prochain lancement**. Les sites et les fenêtres privées ne changent pas. Le style est dans `zen/chrome.css` et `zen/content.css`.

Ces couleurs passent devant celles choisies dans Zen pour chaque espace. Pour les retirer, enlève la ligne `zen/apply.sh` de `hypr/scripts/theme.sh`, puis supprime les fichiers `rice-*.css` du dossier `chrome` de ton profil.

### Les mails (Thunderbird)

L'interface de Thunderbird (barre latérale, dossiers, liste des messages, boutons, sélection) prend les couleurs du thème, **à son prochain lancement**. Les panneaux sont **translucides** (le fond d'écran passe derrière, flouté, comme dans kitty) et la page d'accueil (appel aux dons) est remplacée par un fond uni. La fenêtre de rédaction suit aussi le thème, zone d'écriture comprise (`thunderbird/content.css` ne vise que cette zone : ce style n'est jamais envoyé avec le mail). Quand le mode sombre des mails est actif (la lune dans l'en-tête du message), les mails reçus sont translucides, sur un voile du thème. Lune coupée, ils retrouvent leurs couleurs d'origine sur une page blanche. Le style est dans `thunderbird/chrome.css` : il remplace les variables de couleur de Thunderbird plutôt que chaque élément, pour mieux suivre ses mises à jour. Pour le retirer : même méthode que pour Zen, avec `thunderbird/apply.sh`.

**Mails translucides : une étape avec sudo.** Le cadre qui affiche les mails peint un fond opaque, qu'aucun style ne peut retirer. Un petit script lu par Thunderbird au démarrage (`thunderbird/autoconfig/mozilla.cfg`) lui pose l'attribut qui le rend transparent. Il s'installe dans le dossier du programme :

```bash
sudo install -m 644 ~/dotfiles/thunderbird/autoconfig/autoconfig.js /usr/lib/thunderbird/defaults/pref/autoconfig.js
sudo install -m 644 ~/dotfiles/thunderbird/autoconfig/mozilla.cfg /usr/lib/thunderbird/mozilla.cfg
```

Ce sont des copies (pas des liens) : seul root peut les modifier, puisque ce script tourne avec tous les droits dans Thunderbird. Les mises à jour de Thunderbird ne les effacent pas. Après une modification du script dans le repo, relance ces deux commandes. Pour tout retirer : `sudo rm /usr/lib/thunderbird/mozilla.cfg /usr/lib/thunderbird/defaults/pref/autoconfig.js`.

### La transition en bulle

Quand tu changes de fond, le nouveau s'ouvre comme une **bulle de savon** à partir du curseur. Son reflet prend les couleurs du thème. Le programme (`hypr/transition/bulle.c`) se compile tout seul la première fois.

Pour changer de fond sans transition :

```bash
RICE_NO_TRANSITION=1 ~/.config/hypr/scripts/wallpaper.sh set FICHIER
```

### Les fonds créés par code

Six images générées par `hypr/wallpapers/make.py` : `meduses`, `dunes`, `lune`, `attracteur`, `relief` et `penrose`.

```bash
bash ~/dotfiles/hypr/wallpapers/build.sh
```

### AXOLOTLS 🦎

Un banc d'axolotls en ASCII qui nagent **en 3D** dans le noir, en boucle parfaite de 40 secondes : création du rice, dans la même ambiance que GOLDFISH, mais sans une ligne de son code. `hypr/axolotl/render.py` modélise chaque axolotl en volume (tête large et plate, yeux brillants, sourire, branchies en plumeau, pattes, nageoires, sillons sur les flancs, taches de rousseur) et le filme avec une caméra en perspective : ils viennent vers toi, s'éloignent dans le brouillard, se penchent dans les virages et nagent par à-coups. Leur peau est écrite avec les lettres du mot « axolotl ».

```bash
bash ~/dotfiles/hypr/axolotl/build.sh      # 2 à 5 minutes ; crée axolotls.mp4 et axolotls.png
```

Pour changer leurs couleurs, leur taille, leur trajet ou leur nombre : la liste `SCHOOL` à la fin de `render.py` (une ligne par axolotl : couleur, taille, centre et rayons de son trajet en ellipse, nombre de tours par boucle), et les teintes dans `SKINS`. Plus `z` est petit, plus il passe près de la caméra.

### Les œuvres de JIN2

**GOLDFISH** et **SKIPPED A BEAT** sont des ASCII arts animés de **JIN2** ([@jin_22ee](https://instagram.com/jin_22ee)). Tout le mérite lui revient.

Leur licence interdit de les redistribuer : ils ne sont **pas** dans ce repo. Les scripts les téléchargent chez l'artiste et en font la vidéo sur ta machine.

| Œuvre | Source | Commande |
|---|---|---|
| GOLDFISH | [code source](https://github.com/JIN2-ASCII/-JIN2-ASCII/tree/main/GOLDFISH) | `bash ~/dotfiles/hypr/goldfish/build.sh` |
| SKIPPED A BEAT | [code source](https://github.com/JIN2-ASCII/-JIN2-ASCII/tree/main/SKIPPED-A-BEAT) | `bash ~/dotfiles/hypr/skipped/build.sh` |

Les deux tournent en boucle parfaite, sans coupure visible.

---

## 💓 Un fond qui bat à ton rythme

*SKIPPED A BEAT* existe en deux versions :

- **`skipped-a-beat-calme`** bat toujours à la vitesse d'origine ;
- **`skipped-a-beat`** suit ton pouls.

À la main, `heartbeat.sh 72` le cale sur 72 battements par minute. La vitesse change en douceur et la boucle reste parfaite.

Avec une montre **Withings** (ScanWatch 2), `hypr/heart/withings.py` s'en occupe tout seul : il lit ton dernier pouls toutes les 10 minutes.

<details>
<summary><b>Brancher sa montre Withings (une seule fois)</b></summary>

1. Crée une appli sur [developer.withings.com](https://developer.withings.com). Comme adresse de retour, mets une page à toi, par exemple ta page GitHub.
2. Mets ses identifiants dans `~/.config/rice/withings.json` :
   ```json
   {
     "client_id": "…",
     "client_secret": "…",
     "redirect_uri": "https://…"
   }
   ```
   puis protège le fichier : `chmod 600 ~/.config/rice/withings.json`.
3. Lance `~/.config/hypr/heart/withings.py login`, connecte-toi, puis **copie l'adresse** de la page d'arrivée. Le script la lit tout seul dans le presse-papiers.
4. Pour vérifier : `~/.config/hypr/heart/withings.py bpm`.

> [!IMPORTANT]
> Ce fichier contient un secret : il reste hors du repo. Ne le commit jamais.

Le pouls n'arrive chez Withings qu'après une **synchronisation** de la montre avec l'appli du téléphone. Le fond suit donc ton rythme récent, pas chaque battement.

</details>

---

## 🎮 Jouer à sa Xbox à distance

La console fait tourner le jeu, le PC l'affiche. L'appli est [Greenlight](https://github.com/unknownskl/greenlight), non officielle et open source :

```bash
bash ~/dotfiles/hypr/xbox/install.sh
```

1. Sur la Xbox, active *Paramètres → Appareils et connexions → Fonctionnalités à distance*.
2. Ouvre **Xbox (Greenlight)** dans le lanceur et connecte-toi avec le même compte Microsoft.
3. Branche ou appaire une manette, puis choisis ta console.

Pour moins de latence : console en Ethernet, PC en Wi-Fi 5 GHz. `hypr/scripts/xbox.sh` contourne les pilotes graphiques du paquet, qui plantent sur ce PC.

---

## 🪟 Des sites en applis

Un site dans sa propre fenêtre, avec son icône dans le lanceur. La connexion est gardée, et les liens vers d'autres sites s'ouvrent dans Zen :

```bash
~/dotfiles/webapps/add.sh duolingo https://www.duolingo.com Duolingo \
    https://d35aaqx5ub95lt.cloudfront.net/images/duolingo-touch-icon2.png
~/dotfiles/webapps/add.sh --remove duolingo      # l'enlever
```

**Bloqueur de pubs** (`webapps/adblock.py`), actif dans toutes ces applis :
- les serveurs de pub et de pistage de la [liste de Peter Lowe](https://pgl.yoyo.org/adservers/) sont bloqués. La liste est téléchargée sur le PC et rafraîchie chaque semaine ;
- sur YouTube, dont les pubs viennent de ses propres serveurs, `youtube.css` masque les encarts et `youtube.js` saute les pubs vidéo, son coupé le temps de la pub. YouTube change souvent son site : si des pubs reviennent, ces deux fichiers sont à mettre à jour.

Pour lancer une appli sans bloqueur : `RICE_NO_ADBLOCK=1 ~/dotfiles/webapps/webapp.py NOM ADRESSE`.

**Notifications** : un site peut afficher des notifications (messages WhatsApp…) s'il les demande pour lui-même ; elles passent par mako comme les autres.

Installées ici : Duolingo, YouTube, TikTok, Chess.com, WhatsApp (`add.sh whatsapp https://web.whatsapp.com WhatsApp https://web.whatsapp.com/apple-touch-icon.png`).

Si un site refuse le navigateur (Outlook en ligne affiche « OwaBasicUnsupportedException ») : `RICE_WEBAPP_UA=safari`, à ajouter devant la commande (dans la ligne `Exec=env RICE_WEBAPP_UA=safari …` du fichier `.desktop` de l'appli). L'appli se présente alors comme Safari sur Mac, qui utilise le même moteur.

Dans la fenêtre : <kbd>Ctrl</kbd> + <kbd>R</kbd> recharge, <kbd>Alt</kbd> + <kbd>←</kbd> revient en arrière. Le micro est autorisé pour le site lui-même (exercices de prononciation).

---

## 🔀 Passer de Hyprland à GNOME

<kbd>SUPER</kbd> + <kbd>Maj</kbd> + <kbd>G</kbd> demande à GDM de présélectionner GNOME, puis ferme la session. Il suffit de retaper ton mot de passe.

Depuis GNOME, la commande `switch-session hyprland` fait le chemin inverse. Pour en faire un raccourci, va dans *Paramètres → Clavier → Raccourcis personnalisés*.

---

## 🗂️ Ce qu'il y a dans le repo

```
dotfiles/
├── install.sh              installation complète
├── hypr/
│   ├── hyprland.lua        config principale : raccourcis, règles, démarrage
│   ├── hyprlock.conf       écran de verrouillage
│   ├── hypridle.conf       veille
│   ├── scripts/            barre, thème, fonds, tablette, Bluetooth…
│   ├── quick/              panneau rapide de la barre : son, luminosité, Wi-Fi, Bluetooth
│   ├── capture/            outil de capture : zone tout de suite, panneau caché à gauche (photo/vidéo)
│   ├── tablet/             mode tablette : interface, gestes, clavier
│   ├── transition/         la bulle entre deux fonds (C + OpenGL)
│   ├── expo/               vue d'ensemble des espaces (module hyprexpo)
│   ├── power/              appui long sur le bouton d'alimentation
│   ├── xbox/               Greenlight : jouer à sa Xbox à distance
│   ├── heart/              lecture du pouls chez Withings
│   ├── wallpapers/         les six fonds créés par code
│   ├── axolotl/            le fond animé AXOLOTLS
│   ├── goldfish/           rendu local de GOLDFISH
│   └── skipped/            rendu local de SKIPPED A BEAT
├── waybar/                 les deux barres et leur style
├── webapps/                sites en applis (Duolingo…)
├── thunderbird/            style de Thunderbird (mails)
├── zen/                    style du navigateur Zen
├── gtk/                    style de l'explorateur de fichiers
├── kitty/ fuzzel/ mako/ rofi/
│   └── kitty/rice.bash     # fonctions du terminal (cmatrix sans rectangle), chargées par ~/.bashrc
└── docs/                   images de ce README
```

Les couleurs générées, les programmes compilés et les secrets vivent **hors du repo**, dans `~/.local/state/rice` et `~/.config/rice`.

Pour retoucher la palette Bubblegum, modifie `hypr/scripts/theme.sh`.

---

## 💾 Enregistrer un changement

Après avoir modifié la config, envoie-la sur GitHub :

```bash
cd ~/dotfiles
git status                          # voir ce qui a changé
git add -A                          # tout prendre
git commit -m "ce que j'ai changé"  # enregistrer une version
git push                            # envoyer sur GitHub
```

Pour revenir en arrière sur un fichier pas encore enregistré : `git restore FICHIER`.


---

## 🩹 Dépannage

<details>
<summary><b>Le double appui sur SUPER ne fait plus rien</b></summary>

Après une mise à jour de Hyprland, le module se désactive tout seul. Recompile-le :

```bash
bash ~/dotfiles/hypr/expo/build.sh
```

S'il annonce qu'aucune version n'est vérifiée, la nouvelle version de Hyprland n'est pas encore prévue dans le script : il faut y ajouter le commit compatible de [hyprexpo](https://github.com/sandwichfarm/hyprexpo).
</details>

<details>
<summary><b>Une barre rouge apparaît en haut de l'écran</b></summary>

La config Lua de Hyprland est récente, et une option a peut-être changé de nom. La barre d'erreur donne la ligne fautive. Tu peux aussi lancer :

```bash
hyprctl configerrors
```

Les options qui bougent le plus souvent sont celles du pavé tactile (`tap_to_click`, etc.). Vérifie leur nom exact dans le [wiki Hyprland](https://wiki.hyprland.org).
</details>

<details>
<summary><b>L'écran tourne dans le mauvais sens</b></summary>

Dans `hypr/scripts/autorotate.sh`, échange les valeurs `1` et `3`.
</details>

<details>
<summary><b>La barre ne s'affiche plus</b></summary>

```bash
pkill -f waybar-autohide.sh; pkill waybar
hyprctl dispatch 'hl.dsp.exec_cmd("~/.config/hypr/scripts/waybar-autohide.sh")'
```
</details>

<details>
<summary><b>Le fond ne bat plus à mon rythme</b></summary>

- Vérifie que la montre a été synchronisée récemment avec l'appli Withings.
- Teste `~/.config/hypr/heart/withings.py bpm`. S'il se plaint de la connexion, relance `withings.py login`.
</details>

<details>
<summary><b>Et quand on ferme le capot ?</b></summary>

Pas de raccourci spécial : le système met en veille, et hypridle verrouille juste avant.
</details>

---

## 📄 Licence

Le code de ce repo est sous [licence MIT](LICENSE) : tu peux le copier, le modifier et le partager, en gardant la mention de licence. Elle ne couvre pas ce qui vient d'ailleurs :
- les œuvres de JIN2, qui ne sont pas dans ce repo et restent sous sa licence ;
- `hypr/transition/wlr-layer-shell-unstable-v1.xml`, sous sa propre licence (indiquée dans le fichier) ;
- le module hyprexpo, téléchargé à la compilation (licence BSD-3).

---

<p align="center">
  <sub>Fait avec 🩷 sur un Framework Laptop 12 Bubblegum · œuvres ASCII de <a href="https://instagram.com/jin_22ee">JIN2</a></sub>
</p>
