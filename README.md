# 📸 Rakib Gallery

A lightweight personal Android Gallery Web App built with Node.js + Express.

## ✨ Features

- Browse the phone's shared internal storage directly (no cloud upload/sync)
- Image and video preview
- Folder navigation, file search, and downloads
- File size and modified-date information
- Private browsing history
- Gallery password protection for every API request
- Works with any browser on the same network
- Optional secure remote access through a private VPN/tunnel
- Path traversal and symlink protection
- Android / Termux friendly

## 🚀 Install on Android (Termux)

First grant Termux access to shared internal storage:

    termux-setup-storage

Approve the Android permission prompt once. Then install Node.js and clone the project:

    pkg update
    pkg install nodejs git
    git clone https://github.com/cexyhoon/rakib-gallery-api.git
    cd rakib-gallery-api
    npm install

## 🔐 Configure Gallery Password

Create a `.env` file in the project folder. Choose your own long, unique password:

    cat > .env <<'EOF'
    PORT=3000
    HOST=0.0.0.0
    GALLERY_ROOT=/storage/emulated/0
    GALLERY_PASSWORD=replace-this-with-a-long-private-password
    HISTORY_PASSWORD=replace-this-with-another-password
    EOF

Replace both example passwords before starting. Do not share the Gallery password or expose the server without secure remote access.

## ▶️ Start

    npm start

Open on the phone:

    http://127.0.0.1:3000

The first visit asks for the Gallery password. The browser keeps an HttpOnly login cookie.

## 🌐 Open from another browser

On the same Wi-Fi network, open:

    http://PHONE-LAN-IP:3000

Find the phone's LAN IP with:

    ip addr show wlan0

Use the IPv4 address shown for the Wi-Fi interface. Keep Termux and the server running while browsing.

For access from outside the home/network, use a private VPN such as Tailscale on both devices, or a properly secured HTTPS tunnel. Do not port-forward port 3000 directly to the public internet. Anyone who can reach the server will be able to attempt the Gallery password.

## 📂 Storage Access

The server reads directly from `/storage/emulated/0`; it does not copy files to a cloud server and does not need `sync.py`.

- No per-file picker permissions are required.
- New files appear when the folder is refreshed.
- All regular files and folders exposed by Android shared storage are browsable.
- Android 11+ may restrict `Android/data` and `Android/obb`.
- Android app-private data outside shared storage is not accessible.
- Termux must retain Android storage permission. If storage is unavailable, run `termux-setup-storage` again.

## 🔐 History Vault

Browsing history remains separate for each browser/device identity and is protected by `HISTORY_PASSWORD`.

## 🛡️ Security

- Set a strong `GALLERY_PASSWORD` before use.
- Use a private VPN or HTTPS tunnel for remote access.
- Do not expose port 3000 directly to the public internet.
- The Gallery is read-only: it lists, previews, and downloads files; it does not edit or delete phone files.
- Keep Termux and Android updated.

## 🧰 Development

Check server syntax:

    node --check server.js

Check Git formatting:

    git diff --check

## 📁 Project Structure

    rakib-gallery-api/
    ├── public/
    │   ├── index.html
    │   ├── app.js
    │   └── style.css
    ├── server.js
    ├── package.json
    ├── package-lock.json
    ├── .env
    ├── history.json
    ├── README.md
    ├── LICENSE
    └── .gitignore

## 📜 License

This project is released under the MIT License.

See LICENSE for details.

## 👤 Author

Rakib Hasan

Personal Android / Termux Gallery project.

---

 If you find this project useful, consider giving it a star on GitHub.
