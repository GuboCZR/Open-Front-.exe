# 📱 Tableau de bord téléphone

Contrôle ton Android depuis ton PC : **photos**, **SMS** et **appels dans le casque du PC**.

## Ce que fait ce projet

| Fonction | Comment |
|---|---|
| 🖼️ Photos et vidéos | Serveur local + `adb` (câble USB), affichées dans la page web |
| 💬 SMS | Lecture des 50 derniers SMS via `adb` |
| 🎧 Appels dans le casque du PC | Bluetooth (natif, guide intégré dans la page) |
| 🔔 SMS/notifications en continu | Guide vers Microsoft Phone Link / KDE Connect |

## Installation (une fois pour toutes)

### 1. Téléphone : activer le débogage USB
1. Paramètres → À propos du téléphone → appuie 7 fois sur **Numéro de build**.
2. Retour → **Options pour développeurs** → active **Débogage USB**.
3. Branche le téléphone au PC en USB et accepte la fenêtre « Autoriser le débogage USB ».

### 2. PC : installer adb (platform-tools)
- Télécharge : https://developer.android.com/tools/releases/platform-tools
- Dézippe, puis mets le dossier dans ton PATH (ou colle `adb.exe` à côté de `server.py`).

Vérifie dans un terminal :
```
adb devices
```
→ ton téléphone doit apparaître avec la mention `device`.

### 3. Lancer le tableau de bord
```
python server.py
```
Puis ouvre **http://127.0.0.1:8765** dans ton navigateur.

Le serveur n'écoute que sur ton PC (127.0.0.1) : rien n'est accessible depuis Internet.

## Appels dans le casque du PC (Bluetooth, sans câble)

1. Active le Bluetooth sur le PC et le téléphone.
2. Paramètres → Bluetooth → appaire ton PC.
3. Pendant un appel, choisis **ton PC** comme sortie audio (icône haut-parleur).
4. Windows utilise alors le micro du casque (profil mains libres).

L'onglet « Appels & casque » de la page contient ce guide et un bouton qui ouvre
directement les réglages Bluetooth de Windows.

## Si les SMS restent vides

Certains téléphones (Samsung, Xiaomi récents) bloquent la lecture des SMS par adb.
Dans ce cas, utilise **Microsoft Phone Link** (inclus dans Windows 10/11) :
il affiche SMS, notifications et photos en continu. La page contient un bouton pour l'ouvrir.

## Dépannage

- **« Téléphone débranché »** : vérifie `adb devices`, revalide le débogage USB.
- **Page blanche / erreur** : vérifie que `server.py` tourne et que Python 3 est installé.
- **Photos vides** : les dossiers cherchés sont `/sdcard/DCIM/Camera`, `/sdcard/DCIM`, `/sdcard/Pictures`.
