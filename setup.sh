#!/bin/bash
# ============================================================
# GALILÉE 2026 — Script d'installation et démarrage
# Paroisse Saint Joseph Artisan d'Attécoubé
# ============================================================

set -e

echo ""
echo "╔══════════════════════════════════════════════════════╗"
echo "║         GALILÉE 2026 — Installation                  ║"
echo "║    Paroisse Saint Joseph Artisan d'Attécoubé         ║"
echo "╚══════════════════════════════════════════════════════╝"
echo ""

# 1. Créer l'environnement virtuel
echo "▶ Création de l'environnement virtuel Python..."
python3 -m venv venv
source venv/bin/activate

# 2. Installer les dépendances
echo "▶ Installation des dépendances..."
pip install --upgrade pip -q
pip install -r requirements.txt -q

echo "✓ Dépendances installées"

# 3. Migrations
echo "▶ Création de la base de données..."
python manage.py makemigrations
python manage.py migrate

echo "✓ Base de données créée (SQLite : db.sqlite3)"

# 4. Collecter les fichiers statiques
echo "▶ Collecte des fichiers statiques..."
python manage.py collectstatic --noinput -v 0
echo "✓ Fichiers statiques collectés"

# 5. Créer le superutilisateur admin
echo ""
echo "▶ Création du compte administrateur..."
echo ""
python manage.py createsuperuser --username admin --email admin@galilee2026.ci || true

echo ""
echo "╔══════════════════════════════════════════════════════╗"
echo "║                  ✓ INSTALLATION TERMINÉE             ║"
echo "╠══════════════════════════════════════════════════════╣"
echo "║                                                      ║"
echo "║  Démarrer le serveur :                               ║"
echo "║    source venv/bin/activate                          ║"
echo "║    python manage.py runserver                        ║"
echo "║                                                      ║"
echo "║  Accès :                                             ║"
echo "║    Site :          http://localhost:8000/            ║"
echo "║    Admin :         http://localhost:8000/admin-login/║"
echo "║    Django admin :  http://localhost:8000/admin/      ║"
echo "║                                                      ║"
echo "╚══════════════════════════════════════════════════════╝"
echo ""
