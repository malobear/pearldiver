<p align="center"><img src="brand/logo.svg" alt="Logo de Pearldiver : une perle en forme de bulle de dialogue" width="112"></p>

# Pearldiver : recherchez et relisez votre historique de chat FFXIV

[English](README.md) · [日本語](README.ja.md) · [Deutsch](README.de.md) · **Français**

**Pearldiver est un lecteur gratuit et open source pour les journaux de discussion de Final Fantasy XIV (FFXIV).** Il
recherche dans l'historique enregistré par les plugins Dalamud [Chat 2](https://github.com/Infiziert90/ChatTwo) (ChatTwo) et
[XIV Messenger](https://github.com/NightmareXIV/XIVInstantMessenger), et vous permet de le relire dans votre navigateur,
soirée par soirée, même quand le jeu est fermé. Linkshells, murmures, compagnie libre, équipe, dire et emotes : tout y est.
Rien ne quitte votre ordinateur.

C'est fait pour le lendemain matin : c'était quelle parcelle, on se retrouve à quelle heure, c'était quoi cette chanson ?

**[Télécharger](https://github.com/malobear/pearldiver/archive/refs/heads/main.zip)** · [Installation](#installation) · [Astuces de recherche](#astuces-de-recherche) · [Vie privée](#vie-privée)

![Pearldiver en français, avec le chat d'hier soir et la liste des soirées et des canaux à gauche](docs/screenshots/last-night.fr.png)

## Ce qu'il fait

- **Se lit comme une conversation.** Une soirée va de midi à midi : ce qui continue après minuit reste donc d'un seul tenant.
- **Recherche dans toutes les soirées à la fois.** Cliquez sur un résultat pour retrouver la ligne et tout ce qui s'est dit autour.
- **Fonctionne sans le jeu.** Il lit l'historique que vos plugins ont déjà enregistré.
- **Accepte Chat 2, Messenger ou les deux.** Un murmure enregistré par les deux n'apparaît qu'une fois.
- **Se met à jour pendant que vous jouez.** Les nouveaux messages arrivent en quelques secondes.
- **N'affiche que les canaux de votre choix.** Vous pouvez renommer vos linkshells comme vous voulez.
- **Parle français, anglais, japonais et allemand.** Il suit d'abord la langue de votre navigateur, et le menu en haut à gauche permet d'en changer. Le chat lui-même n'est pas traduit.

## Installation

Il vous faut Python 3.9 ou plus récent, et au moins un de ces plugins, qui enregistrent l'historique :

- **[Chat 2](https://github.com/Infiziert90/ChatTwo)** enregistre tous les canaux. C'est celui que nous conseillons.
- **[XIV Messenger](https://github.com/NightmareXIV/XIVInstantMessenger)** enregistre les murmures, ainsi que les canaux ouverts dans ses onglets.

1. **[Téléchargez Pearldiver](https://github.com/malobear/pearldiver/archive/refs/heads/main.zip)** et décompressez-le dans un dossier où il pourra rester.
2. **Lancez-le :**
   - **Windows :** installez [Python](https://www.python.org/downloads/) si besoin, puis double-cliquez sur `pearldiver.py`.
   - **Mac :** ouvrez le Terminal dans le dossier et tapez `python3 pearldiver.py`. Si votre Mac propose d'installer des outils de développement, acceptez.
   - **Linux :** tapez `python3 pearldiver.py` dans le dossier.
3. Votre navigateur s'ouvre sur `http://localhost:4714`. C'est tout.

Juste pour voir ? `python3 pearldiver.py --demo` l'ouvre avec des conversations inventées, sans le jeu.

## Astuces de recherche

| Tapez | Pour trouver |
|---|---|
| `cherry tree` | Les messages avec les deux mots, dans n'importe quel ordre |
| `"cherry tree"` | Ces mots exactement côte à côte |
| `from:tilly` | Tout ce que Tilly a dit |
| `from:tilly plot` | Les messages de Tilly avec le mot « plot » |

La recherche porte sur les canaux cochés. Appuyez sur `/` pour aller au champ de recherche.

## Réglages

Les réglages sont facultatifs. Copiez `settings.example.json` sous le nom `settings.json` et changez ce que vous voulez.
`names` renomme les canaux, et `start_with` choisit ceux qui sont cochés au départ. Les linkshells vont de `ls1` à `ls8`, et
les linkshells inter-Mondes de `cwls1` à `cwls8`. Si aucun historique n'est trouvé, indiquez le dossier de Chat 2 dans
`folder`, ou celui des journaux de Messenger dans `messenger_folder`. Les détails sont dans le
[README en anglais](README.md#settings).

## Vie privée

- **Rien n'est envoyé.** Pas de compte, pas de statistiques, aucune connexion vers l'extérieur.
- **Seul votre ordinateur peut ouvrir la page.** Elle n'est pas visible sur votre réseau.
- **Votre historique n'est jamais modifié.** Pearldiver lit une copie de la base de données et ne peut rien abîmer de ce que le jeu utilise.
- **Il ne touche pas au jeu.** Ce n'est pas un plugin, et il ne peut pas envoyer de messages.

Votre chat contient aussi les mots des autres. Demandez-leur avant de partager un journal ou une capture d'écran.

## Vos retours

Un problème, ou une phrase qui sonne faux ? [Dites-le ici](https://github.com/malobear/pearldiver/issues), en français si vous préférez.

Pearldiver est un projet de fan, sans lien avec les développeurs de Chat 2 ou de XIV Messenger, Dalamud, XIVLauncher ou
Square Enix. FINAL FANTASY est une marque déposée de Square Enix Holdings Co., Ltd. Licence : [MIT](LICENSE).
